from pathlib import Path
from typing import Literal
import cantera as ct
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
app=FastAPI(title='Combustion Studio')
class Case(BaseModel):
    mode: Literal['equilibrium','sweep','ignition','flame']='equilibrium'
    mechanism: Literal['gri30.yaml','h2o2.yaml']='gri30.yaml'
    fuel: str=Field('CH4:1',max_length=500)
    oxidizer: str=Field('O2:1,N2:3.76',max_length=500)
    temperature: float=Field(298.15,ge=200,le=2500)
    pressure: float=Field(1.01325,gt=0,le=100)
    phi: float=Field(1,gt=0,le=5)
    phi_min: float=Field(.4,gt=0,le=5)
    phi_max: float=Field(1.8,gt=0,le=5)
    points: int=Field(31,ge=2,le=100)
    duration: float=Field(.05,gt=0,le=10)
    width: float=Field(.03,ge=.001,le=.3)
    reactor: Literal['volume','pressure']='volume'
def gas_for(c,phi=None):
    g=ct.Solution(c.mechanism); g.TP=c.temperature,c.pressure*1e5
    g.set_equivalence_ratio(c.phi if phi is None else phi,c.fuel,c.oxidizer)
    return g
def composition(g): return dict(zip(g.species_names,map(float,g.X)))
def simulate(c):
    g=gas_for(c); metrics={'Oxidizer/fuel [kg/kg]':float(g.stoich_air_fuel_ratio(c.fuel,c.oxidizer)/c.phi),'Lambda':1/c.phi}; series={}; species=[s for s in ['OH','CO','CO2','NO','NO2','O2','H2O','H2'] if s in g.species_names]
    if c.mode in ('equilibrium','sweep'):
        g.equilibrate('HP'); metrics.update({'Adiabatic T [K]':float(g.T),'Density [kg/m³]':float(g.density),'cp [J/kg K]':float(g.cp_mass),'Gamma':float(g.cp_mass/g.cv_mass)})
        if c.mode=='sweep':
            if c.phi_min>=c.phi_max: raise ValueError('phi_min must be below phi_max')
            phis=np.linspace(c.phi_min,c.phi_max,c.points); series={'phi':phis.tolist(),'Temperature [K]':[],**{s+' [mol %]':[] for s in species}}
            for p in phis:
                q=gas_for(c,float(p)); q.equilibrate('HP'); series['Temperature [K]'].append(float(q.T))
                for s in species: series[s+' [mol %]'].append(float(q[s].X[0]*100))
    elif c.mode=='ignition':
        r=(ct.IdealGasReactor if c.reactor=='volume' else ct.IdealGasConstPressureReactor)(g); net=ct.ReactorNet([r]); times=np.linspace(0,c.duration,501); temps=[]; series={'Time [ms]':(times*1000).tolist(),'Temperature [K]':temps,'Pressure [bar]':[],**{s+' [mol %]':[] for s in species}}
        for t in times:
            net.advance(float(t)); q=r.thermo; temps.append(float(r.T)); series['Pressure [bar]'].append(float(q.P/1e5))
            for s in species: series[s+' [mol %]'].append(float(q[s].X[0]*100))
        peak=int(np.argmax(np.gradient(temps,times))); metrics.update({'Ignition delay [ms]':float(times[peak]*1000) if max(temps)-temps[0]>=200 and 0<peak<len(times)-1 else None,'Final T [K]':temps[-1]}); g=r.thermo
    else:
        f=ct.FreeFlame(g,width=c.width); f.transport_model='mixture-averaged'; f.set_refine_criteria(ratio=3,slope=.08,curve=.12); f.solve(loglevel=0,auto=True)
        metrics.update({'Flame speed [cm/s]':float(f.velocity[0]*100),'Final T [K]':float(f.T[-1])}); series={'Distance [mm]':(f.grid*1000).tolist(),'Temperature [K]':f.T.tolist(),'Heat release [W/m³]':f.heat_release_rate.tolist(),**{s+' [mol %]':(f.X[g.species_index(s)]*100).tolist() for s in species}}; g.TPX=f.T[-1],g.P,f.X[:,-1]
    return {'input':c.model_dump(),'cantera':ct.__version__,'metrics':metrics,'series':series,'composition':composition(g)}
@app.post('/api/simulate')
def run(c:Case):
    try: return simulate(c)
    except (ct.CanteraError,ValueError,RuntimeError) as e: raise HTTPException(422,str(e)) from e
@app.get('/api/health')
def health(): return {'cantera':ct.__version__}
app.mount('/',StaticFiles(directory=Path(__file__).parent/'static',html=True),name='static')
