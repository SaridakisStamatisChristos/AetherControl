"""Explicit supported unit vocabulary. No automatic graph-edge conversion."""
from .errors import ControlError
from .models import array

UNITS={
    "1":("dimensionless",1.,"1"),
    "s":("time",1.,"s"),"ms":("time",.001,"s"),
    "m":("length",1.,"m"),"cm":("length",.01,"m"),"mm":("length",.001,"m"),
    "m/s":("velocity",1.,"m/s"),"m/s^2":("acceleration",1.,"m/s^2"),
    "rad":("angle",1.,"rad"),"deg":("angle",.017453292519943295,"rad"),
    "rad/s":("angular_velocity",1.,"rad/s"),"rpm":("angular_velocity",.10471975511965977,"rad/s"),
    "rad/s^2":("angular_acceleration",1.,"rad/s^2"),
    "N":("force",1.,"N"),"N*m":("torque",1.,"N*m"),
    "kg":("mass",1.,"kg"),"A":("current",1.,"A"),"V":("voltage",1.,"V"),
    "K":("temperature",1.,"K"),"Pa":("pressure",1.,"Pa"),
    "1/s":("rate",1.,"1/s"),"A/s":("current_rate",1.,"A/s"),"V/s":("voltage_rate",1.,"V/s"),
    "N/s":("force_rate",1.,"N/s"),"N*m/s":("torque_rate",1.,"N*m/s"),
    "K/s":("temperature_rate",1.,"K/s"),
}
DERIVATIVE={"1":"1/s","m":"m/s","m/s":"m/s^2","rad":"rad/s","rad/s":"rad/s^2","A":"A/s","V":"V/s","N":"N/s","N*m":"N*m/s","K":"K/s"}

def validate_unit(u,canonical_only=True):
    if not isinstance(u,str) or u not in UNITS:
        raise ControlError("unsupported unit",str(u),"UNIT_MISMATCH")
    if canonical_only and UNITS[u][2]!=u:
        raise ControlError("convert explicitly to canonical SI before modeling",u,"UNIT_MISMATCH")
    return u

def convert(value,source,target):
    validate_unit(source,False);validate_unit(target,False)
    a,b=UNITS[source],UNITS[target]
    if a[0]!=b[0]: raise ControlError("incompatible dimensions",f"{source}->{target}","UNIT_MISMATCH")
    return array(array(value)*a[1]/b[1])

def channel_units(value,width):
    u=[value]*width if isinstance(value,str) else value
    if not isinstance(u,(list,tuple)) or len(u)!=width: raise ControlError("unit channel count","port","UNIT_MISMATCH")
    return tuple(validate_unit(x) for x in u)

def derivative_unit(unit):
    if unit not in DERIVATIVE: raise ControlError("explicit supported derivative unit required",unit,"UNIT_MISMATCH")
    return DERIVATIVE[unit]
