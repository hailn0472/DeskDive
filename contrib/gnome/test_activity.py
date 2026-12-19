import unittest
import activity


def event(kind, code, value):
    return activity.EVENT.pack(0, 0, kind, code, value)


class SensorTests(unittest.TestCase):
    def test_no_key_identity(self):
        for code in range(2, 256):
            self.assertEqual(activity.signal(event(1, code, 1)), b'A')
            self.assertEqual(activity.signal(event(1, code, 0)), b'')

    def test_escape(self):
        self.assertEqual(activity.signal(event(1, 1, 1)), b'E')
        self.assertEqual(activity.signal(event(1, 1, 2)), b'A')

    def test_mouse(self):
        for body in [event(1, 272, 1), event(2, 0, 1), event(3, 1, 122)]:
            self.assertEqual(activity.signal(body), b'A')

    def test_overrun(self):
        with self.assertRaises(RuntimeError):
            activity.signal(event(0, 3, 0))


if __name__ == '__main__':
    unittest.main()
