"""Step 1 of another car: its model in car space.   python3 -I pipeline/cars/shape.py sierra model.glb work_folder [donor.glb]           -> work/shape.npz"""
import importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import Shape
car = importlib.import_module(sys.argv[1]); s = Shape(sys.argv[2], *sys.argv[4:5]); meta = car.build(s); s.save(sys.argv[3], **meta)
