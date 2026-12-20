from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from game.screenshots import save_capture


class ScreenshotTests(unittest.TestCase):
    stamp=datetime(2026,12,18,8,46,12,123456)

    def test_same_page_and_timestamp_no_overwrite(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)/'screenshots'
            def capture(data):
                return save_capture(folder,12,lambda stream,name:stream.write(data),self.stamp)
            first=capture(b'first'); second=capture(b'second'); third=capture(b'third')
            self.assertEqual(first.name,'esb_12_20261218_084612_123456.png')
            self.assertEqual(second.name,'esb_12_20261218_084612_123456_001.png')
            self.assertEqual(third.name,'esb_12_20261218_084612_123456_002.png')
            self.assertEqual([p.read_bytes() for p in (first,second,third)],[b'first',b'second',b'third'])

    def test_failure_does_not_destroy_existing_capture(self):
        with TemporaryDirectory() as tmp:
            first=save_capture(tmp,12,lambda f,n:f.write(b'original'),self.stamp)
            def fail(stream,name):
                stream.write(b'incomplete')
                raise OSError('disk write failed')
            with self.assertRaises(OSError):save_capture(tmp,12,fail,self.stamp)
            self.assertEqual(list(Path(tmp).iterdir()),[first])
            self.assertEqual(first.read_bytes(),b'original')

    def test_page_and_png_name_hint(self):
        with TemporaryDirectory() as tmp:
            names=[]
            path=save_capture(tmp,18,lambda f,n:(names.append(n),f.write(b'png')),self.stamp)
            self.assertEqual(names,[path.name])
            self.assertTrue(path.name.startswith('esb_18_'))
            self.assertEqual(path.suffix,'.png')
