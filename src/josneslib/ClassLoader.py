import os
import sys
import importlib.util
from pathlib import Path
from typing import Dict, Type, Optional
from josneslib.Flow import Flow

class FlowModel:
    name: str
    beautiful_name: str
    class_ref: Type[Flow]
    
    def __init__(self, name: str, beautiful_name: str, class_ref: Type[Flow]):
        self.name = name
        self.beautiful_name = beautiful_name
        self.class_ref = class_ref

class ClassLoader:

    def __init__(self, database: Dict[str, FlowModel], path: str = "/app/flow"):
        """
        Inicializa el ClassLoader.
        """
        
        self.database = database
        self.path = Path(path)
        
        if not self.path.exists():
            self.path.mkdir(parents=True, exist_ok=True)
        
        if not self.path.is_dir():
            raise Exception(f"La ruta no es un directorio: {self.path}")
    
    def load_flows(self) -> None:
        """
        Busca y carga todos los archivos Python en la ruta.
        """
        
        python_files = list(self.path.glob("*.py"))
        
        if not python_files:
            return
        
        for py_file in python_files:
            if py_file.name.startswith("_"):
                continue
            try:
                self._load_flow_from_file(py_file)
            except Exception:
                continue
    
    def _load_flow_from_file(self, py_file: Path) -> None:
        """
        Carga una clase FlowScript de un archivo Python.
        """
        
        module_name = py_file.stem  # nombre sin extensión
        
        # Crear especificación de módulo
        spec = importlib.util.spec_from_file_location(module_name, py_file)
        if spec is None or spec.loader is None:
            return
        
        # Cargar módulo
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        
        try:
            spec.loader.exec_module(module)
        except Exception:
            return
        
        # Buscar clase FlowScript
        if not hasattr(module, "FlowScript"):
            return

        flow_class = getattr(module, "FlowScript")
        
        # Validar que hereda de Flow
        if not issubclass(flow_class, Flow):
            return
        
        # Validar que tiene atributo 'name'
        if not hasattr(flow_class, "name"):
            return
        
        # Validar que tiene atributo 'beautiful_name'
        if not hasattr(flow_class, "beautiful_name"):
            return
        
        name = flow_class.name
        beautiful_name = flow_class.beautiful_name
        
        # Validar que name es string
        if not isinstance(name, str):
            return
        
        # Validar que beautiful_name es string
        if not isinstance(beautiful_name, str):
            return
        
        # Validar que name no está duplicado
        if name in self.database:
            return
        
        # Guardar en database
        self.database[name] = FlowModel(name=name, beautiful_name=beautiful_name, class_ref=flow_class)
        
    def get_flow(self, name: str) -> Optional[Type[Flow]]:
        """
        Obtiene una clase FlowScript cargada por nombre.
        """
        
        FlowModel = self.database.get(name)
        if FlowModel is None:
            return None
        
        return FlowModel.class_ref
    
    def get_flow_options_schema(self, name: str) -> Optional[Dict[str, str]]:
        """
        Obtiene el esquema de opciones de un FlowScript por nombre.
        """
        
        FlowModel = self.database.get(name)
        if FlowModel is None:
            return None
        
        flow_class = FlowModel.class_ref
        if not hasattr(flow_class, "get_options_model"):
            return None
            
        options_schema = flow_class.get_options_model()
        
        response = {
            'name': FlowModel.name,
            'beautiful_name': FlowModel.beautiful_name,
            'options_schema': options_schema
        }
        
        return response
    
    def list_flows(self) -> list:
        """
        Retorna una lista con los nombres de todos los flujos cargados.
        """
        response = []
        
        for flow_model in self.database.values():
            response.append({
                "name": flow_model.name,
                "beautiful_name": flow_model.beautiful_name
            })
        
        return response
    
    def unload_flow(self, name: str) -> bool:
        """
        Descarga un flujo del database.
        """
        
        if name in self.database:
            del self.database[name]
            return True
        return False
    
    def reload_flows(self) -> None:
        """Limpia el database y recarga todos los flujos."""
        
        self.database.clear()
        self.load_flows()
