"""Non-overwriting F12 screenshot storage, independent of the renderer."""
from datetime import datetime
from pathlib import Path


def save_capture(folder,page,write,now=None):
    """Save via write(binary_file, png_name); reserve each path exclusively.

    A timestamp identifies the image across sessions. An incrementing suffix
    handles same-microsecond captures, clock rollback and concurrent instances.
    On an encoding failure, remove only the file this call created.
    """
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    stamp=(now if now is not None else datetime.now()).strftime('%Y%m%d_%H%M%S_%f')
    base=f'esb_{page:02d}_{stamp}'
    sequence=0
    while True:
        suffix=f'_{sequence:03d}' if sequence else ''
        path=folder/f'{base}{suffix}.png'
        try:
            stream=path.open('xb')
        except FileExistsError:
            sequence+=1
            continue
        try:
            with stream:
                write(stream,path.name)
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        return path
