"""Quasi-static two-pad grasp model; educational, not hardware control.
SI units. Equal opposed normal forces; no rotation, deformation dynamics or contact solver.
"""
from dataclasses import dataclass, asdict, replace
from math import isfinite
from .physics3d import Scenario, simulate, R, G

@dataclass(frozen=True)
class Grip:
    opening_m: float = .12
    min_opening_m: float = .075
    stiffness_n_m: float = 1800.
    max_normal_n: float = 8.
    friction_left: float = .6
    friction_right: float = .6
    area_left_m2: float = .0004
    area_right_m2: float = .0004
    pressure_limit_pa: float = 60000.
    safety_factor: float = 1.2


def assess(mass: float, grip: Grip, diameter: float = 2*R) -> dict:
    values = (mass, diameter, *asdict(grip).values())
    if not all(isfinite(v) for v in values):
        raise ValueError('Parâmetro não finito')
    g=grip
    if not (.05 <= mass <= 3 and .01 <= diameter <= .3 and 0 < g.min_opening_m <= g.opening_m <= .4
            and 10 <= g.stiffness_n_m <= 100000 and 0 <= g.max_normal_n <= 30
            and 0 <= g.friction_left <= 1.5 and 0 <= g.friction_right <= 1.5
            and 1e-6 <= g.area_left_m2 <= .01 and 1e-6 <= g.area_right_m2 <= .01
            and 100 <= g.pressure_limit_pa <= 1e7 and 1 <= g.safety_factor <= 3):
        raise ValueError('Parâmetros de contato fora dos limites')
    accessible = g.opening_m >= diameter and g.min_opening_m <= diameter
    compression = max(0., (diameter-g.min_opening_m)/2) if accessible else 0.
    normal = min(g.max_normal_n,g.stiffness_n_m*compression)
    pads = [dict(side=side, normal_n=normal, friction=mu, pressure_pa=normal/area,
                 tangential_limit_n=normal*mu) for side,mu,area in [('left',g.friction_left,g.area_left_m2),('right',g.friction_right,g.area_right_m2)]]
    capacity=sum(p['tangential_limit_n'] for p in pads)
    required=mass*G*g.safety_factor
    if not accessible: reason='Geometria incompatível com a abertura da pinça'
    elif normal <= 0: reason='Sem força normal de contato'
    elif max(p['pressure_pa'] for p in pads)>g.pressure_limit_pa: reason='Pressão excede o limite do material'
    elif capacity < required: reason='Margem de sustentação insuficiente'
    else: reason='Pré-validação de contato aprovada'
    return dict(accepted=reason=='Pré-validação de contato aprovada', reason=reason, pads=pads,
                compression_m=compression, capacity_n=capacity, required_n=required,
                margin_n=capacity-required, diameter_m=diameter, model='two-pad-quasistatic-v1')


def simulate_grip(scene: Scenario, grip: Grip) -> dict:
    contact=assess(scene.mass,grip)
    if not contact['accepted']:
        return dict(contact=contact, episode=None, success=False)
    # Equal opposed normal forces; sum of tangential capacities preserved by averaging friction.
    equivalent=replace(scene, friction=(grip.friction_left+grip.friction_right)/2,
                       normal=contact['pads'][0]['normal_n'])
    episode=simulate(equivalent)
    return dict(contact=contact, episode=episode, success=episode['success'])
