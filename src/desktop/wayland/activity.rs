//! The systemd socket is in root-owned /run. No device handles or keycodes
//! cross this boundary. A missing heartbeat blocks new input independently
//! of the owner's event loop.
use super::*;
use futures::channel::mpsc as channel;

const LIMIT: Duration = Duration::from_millis(300);
type Events = channel::Receiver<Result<InputEvent, DesktopError>>;
pub(super) struct Monitor {
    beat: Arc<Mutex<Option<Instant>>>,
    events: Mutex<Option<Events>>,
    pub(super) sender: channel::Sender<Result<InputEvent, DesktopError>>,
}

fn error(reason: impl std::fmt::Display) -> DesktopError {
    DesktopError::Unavailable(format!("DeskDive activity sensor: {reason}"))
}

impl Monitor {
    pub(super) fn open() -> Result<Self, DesktopError> {
        let mut socket = UnixStream::connect("/run/deskdive-activity.sock").map_err(error)?;
        socket
            .set_read_timeout(Some(Duration::from_secs(4)))
            .map_err(error)?;
        let mut byte = [0];
        socket.read_exact(&mut byte).map_err(error)?;
        if byte != [b'H'] {
            return Err(error("missing handshake"));
        }
        socket.set_read_timeout(Some(LIMIT)).map_err(error)?;
        let beat = Arc::new(Mutex::new(Some(Instant::now())));
        let health = beat.clone();
        let (mut tx, rx) = channel::channel(256);
        let sender = tx.clone();
        std::thread::Builder::new()
            .name("deskdive-activity".into())
            .spawn(move || {
                while !tx.is_closed() && socket.read_exact(&mut byte).is_ok() {
                    let key = match byte[0] {
                        b'H' => {
                            *health.lock().unwrap() = Some(Instant::now());
                            continue;
                        }
                        b'E' => "Escape",
                        b'A' => "PhysicalActivity",
                        _ => break,
                    };
                    // Generic activity requests takeover; it cannot authorize a review.
                    let event = InputEvent {
                        at: tokio::time::Instant::now(),
                        source: InputSource::Physical,
                        server_time_ms: None,
                        kind: InputKind::Key {
                            key: key.into(),
                            pressed: true,
                        },
                    };
                    if tx.try_send(Ok(event)).is_err() {
                        break;
                    }
                }
                *health.lock().unwrap() = None;
                let _ = tx.try_send(Err(error("connection lost")));
                tx.close_channel();
            })
            .map_err(error)?;
        Ok(Self {
            beat,
            events: Mutex::new(Some(rx)),
            sender,
        })
    }
    pub(super) fn healthy(&self) -> bool {
        self.beat
            .lock()
            .unwrap()
            .is_some_and(|at| at.elapsed() < LIMIT)
    }
    pub(super) fn events(&self) -> BoxStream<'static, Result<InputEvent, DesktopError>> {
        match self.events.lock().unwrap().take() {
            Some(rx) => Box::pin(rx),
            None => Box::pin(futures::stream::once(async {
                Err(error("already consumed"))
            })),
        }
    }
}
