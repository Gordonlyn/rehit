"""ReHit 物理模块：球的飞行、相机投影、从像素反推出球。只依赖 numpy。"""
from .flight import Ball, air_density, launch_to_vectors, simulate, outcome, net_height
from .camera import Camera, calibrate
from .fit import fit_shot, predict, counterfactual, PRIOR
from .bounce import bounce, second_bounce, restitution_from_times
