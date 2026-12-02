"""区块注册表（校园规模）：顺序即原理区块里的讲解顺序。"""
from . import power, datacenter, exchanger, heatpump, buffer_tank, substation, canteen, space_heat, greenhouse, cooler

BLOCKS = {m.INFO['id']: m for m in (power, datacenter, exchanger, heatpump, buffer_tank, substation, canteen, space_heat, greenhouse, cooler)}
