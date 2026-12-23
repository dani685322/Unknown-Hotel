# The portraits of the Rosace (rush.webp) and of Clatter (clatter.webp), painted alone: the same painter, and where the two
# of them stand. portraits.py has the same two lines now, so it paints them just like this file does.
# blender --background --factory-startup --threads 2 --python portraits_rosace_clatter.py -- <quick|both> <folder for raw renders> [rush] [clatter]
import os
import sys

HERE_ = os.path.dirname(os.path.abspath(__file__))
NEW = """
SITTERS['rush'] = dict(file='rosace', clip='scream', at=0.37, face='rose_mesh', spot=(0.50, 0.48), tall=3.20, turn=-24, rise=-5, cloth=PRUSSIAN, light=(40, 26, 4))
SITTERS['clatter'] = dict(file='clatter', clip='fly', at=0.045, face='stack_mesh', spot=(0.50, 0.50), tall=3.80, turn=27, rise=5, cloth=UMBER, light=(40, 24, 5), glow=1.6)
"""
path = os.path.join(HERE_, 'portraits.py')
text = open(path, encoding='utf8').read()
mark = 'ORDER = [*SITTERS'
assert text.count(mark) == 1
if len(sys.argv[sys.argv.index('--') + 1:]) < 3:
    sys.argv += ['rush', 'clatter']
exec(compile(text.replace(mark, NEW + mark), path, 'exec'), {'__name__': '__main__', '__file__': path})
