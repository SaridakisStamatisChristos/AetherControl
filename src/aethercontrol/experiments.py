from importlib.resources import files
from .schema import Project,load_project

def names():
    return sorted(p.name[:-5] for p in files("aethercontrol").joinpath("data").iterdir() if p.name.endswith(".json"))

def example(name):
    if name not in names(): raise ValueError("unknown example")
    return load_project(files("aethercontrol").joinpath("data",name+".json"))
