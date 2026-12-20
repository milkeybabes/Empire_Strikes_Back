import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from game.avi import AviWriter, FPS, SIZE

class AviTests(unittest.TestCase):
    def check_avi(self, path, count):
        data = path.read_bytes()
        self.assertEqual(data[:4], b'RIFF')
        self.assertEqual(struct.unpack_from('<I',data,4)[0], len(data)-8)
        ah = data.index(b'avih')+8
        sh = data.index(b'strh')+8
        sf = data.index(b'strf')+8
        self.assertEqual(data[sh:sh+8], b'vidsDIB ')
        self.assertEqual(struct.unpack_from('<I',data,ah+16)[0],count)
        self.assertEqual(struct.unpack_from('<III',data,sh+20),(1,FPS,0))
        self.assertEqual(struct.unpack_from('<I',data,sh+32)[0],count)
        self.assertEqual(struct.unpack_from('<HHI',data,sf+12),(1,24,0))
        movi = data.index(b'movi')
        idx = data.index(b'idx1')+8
        frames = []
        for i in range(count):
            tag, flags, off, n = struct.unpack_from('<4sIII',data,idx+i*16)
            self.assertEqual((tag,flags),(b'00db',0x10))
            self.assertEqual(data[movi+off:movi+off+8],tag+struct.pack('<I',n))
            frames.append(data[movi+off+8:movi+off+8+n])
        return frames

    def test_pixels_and_padding(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.avi'
            rgb = bytes(range(18))
            with AviWriter(path,(3,2)) as w:
                w.write(rgb)
                with self.assertRaises(ValueError):
                    w.write(b'wrong')
            self.assertEqual(self.check_avi(path,1), [bytes([11,10,9,14,13,12,17,16,15,0,0,0,2,1,0,5,4,3,8,7,6,0,0,0])])

    def test_container_index_and_length(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.avi'
            with AviWriter(path,(3,2)) as w:
                for i in range(7):
                    w.write(bytes([i])*18)
                self.assertEqual(w.frames_total,7)
            w.close()
            self.check_avi(path,7)
            with self.assertRaises(FileExistsError):
                AviWriter(path)

    def test_internal_segments_preserve_total_count_and_order(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.avi'
            with patch('game.avi.SUPER_CAPACITY', 16), patch('game.avi.LIMIT', 800):
                with AviWriter(path,(3,2)) as w:
                    for i in range(25):
                        w.write(bytes([i])*18)
                    self.assertEqual(w.frames_total,25)
            self.assertEqual(list(Path(folder).glob('*.avi')), [path])
            data=path.read_bytes()
            p=0; segments=0
            while p<len(data):
                self.assertEqual(data[p:p+4],b'RIFF')
                self.assertEqual(data[p+8:p+12],b'AVI ' if p==0 else b'AVIX')
                p+=8+struct.unpack_from('<I',data,p+4)[0]
                segments+=1
            self.assertEqual(p,len(data))
            self.assertGreater(segments,1)
            ix=data.index(b'indx')+8
            count=struct.unpack_from('<I',data,ix+4)[0]
            self.assertEqual(count,segments)
            frames=[]
            for i in range(count):
                off,n,duration=struct.unpack_from('<QII',data,ix+24+16*i)
                self.assertEqual(data[off:off+4],b'ix00')
                self.assertEqual(struct.unpack_from('<I',data,off+4)[0]+8,n)
                base=struct.unpack_from('<Q',data,off+20)[0]
                self.assertEqual(struct.unpack_from('<I',data,off+12)[0],duration)
                for j in range(duration):
                    rel,size=struct.unpack_from('<II',data,off+32+8*j)
                    self.assertEqual(data[base+rel-8:base+rel-4],b'00db')
                    self.assertEqual(size,24)
                    frames.append(data[base+rel])
            self.assertEqual(frames,list(range(25)))
            self.assertEqual(struct.unpack_from('<I',data,data.index(b'dmlh')+8)[0],25)
            self.assertEqual(struct.unpack_from('<I',data,data.index(b'strh')+8+32)[0],25)

    def test_finalizes_on_exception(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.avi'
            with self.assertRaises(RuntimeError):
                with AviWriter(path,(2,2)) as w:
                    w.write(bytes(12))
                    raise RuntimeError('stop')
            self.assertTrue(w.f.closed)
            self.check_avi(path,1)

    def test_defaults(self):
        self.assertEqual((SIZE,FPS),((640,480),60))
