import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from game import recording
from game.avi import AviWriter

class RecordingTests(unittest.TestCase):
    def test_wall_clock_gap_keeps_real_duration(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'test.avi'
            with patch.object(recording,'AviWriter',lambda p:AviWriter(p,(2,2))):
                r=recording.Recording(path)
                r.submit(10.,bytes(12),phase='walkers')
                r.submit(10.+1/60,bytes([20])*12,phase='walkers')
                r.submit(10.+4/60,bytes([40])*12,phase='walkers')
                r.close()
            self.assertEqual(r.writer.frames_total,5)
            self.assertEqual(r.held,2)
            data=path.read_bytes(); start=data.index(b'movi')+4
            self.assertEqual([data[start+i*24+8] for i in range(5)],[0,20,20,20,40])
            with path.with_suffix('.csv').open() as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),3)
            self.assertAlmostEqual(float(rows[-1]['frame_interval_ms']),50.,places=3)
            self.assertEqual(rows[-1]['phase'],'walkers')

    def test_faster_than_output_keeps_latest_image(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'test.avi'
            with patch.object(recording,'AviWriter',lambda p:AviWriter(p,(2,2))):
                r=recording.Recording(path)
                r.submit(0.,bytes(12));r.submit(.002,bytes([30])*12);r.close()
            self.assertEqual(r.writer.frames_total,1)
            self.assertEqual(r.coalesced,1)
            data=path.read_bytes(); self.assertEqual(data[data.index(b'movi')+12],30)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'existing.avi';path.write_bytes(b'existing')
            with self.assertRaises(FileExistsError):recording.Recording(path)
            self.assertEqual(path.read_bytes(),b'existing')
            self.assertFalse(path.with_suffix('.csv').exists())
