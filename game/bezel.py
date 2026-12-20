"""Display the supplied 1920 by 1080 artwork with its original alpha channel."""
from functools import lru_cache
from pathlib import Path
from game.viewport import BEZEL_SIZE

PATH=Path(__file__).resolve().parents[1]/'assets'/'bezel.webp'


@lru_cache(maxsize=1)
def source():
    import pygame
    surface=pygame.image.load(str(PATH))
    if surface.get_size()!=BEZEL_SIZE or not surface.get_masks()[3]:
        raise ValueError('Expected the supplied transparent 1920 by 1080 bezel')
    return surface


@lru_cache(maxsize=1)
def artwork(width,height):
    import pygame
    surface=source()
    if (width,height)==BEZEL_SIZE:return surface
    return pygame.transform.smoothscale(surface,(width,height))
