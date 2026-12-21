"""Six executable benches; backend dispatch, not GUI integration."""
from .core import compare,record,export
from .experiments import investigate
from .fallbacks import polynomial,dynamic,adjusted

def run(name, **data):
    actions={"Matemática":polynomial,"Dinâmica":dynamic,"Causalidade":adjusted,
             "Experimentos":investigate,"Estatística":compare,"Refutação":lambda x,y:investigate(x,y)["refutation"]}
    return actions[name](**data)
