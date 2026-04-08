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
        Carga una clase FlowScript de un archivo Python forzando la recarga del disco.
        """
        module_name = py_file.stem  
        
        # 1. Limpieza total del caché de Python para este módulo
        if module_name in sys.modules:
            del sys.modules[module_name]

        try:
            # 2. Configurar la carga desde el archivo físico
            spec = importlib.util.spec_from_file_location(module_name, py_file)
            if spec is None or spec.loader is None:
                return
            
            # 3. Crear el módulo y ejecutarlo (Aquí es donde se lee el código nuevo)
            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module # Registrarlo antes de ejecutar
            spec.loader.exec_module(module)
            
            # 4. Buscar la clase FlowScript
            if not hasattr(module, "FlowScript"):
                return

            flow_class = getattr(module, "FlowScript")
            
            # 5. Validaciones (Hereda de Flow, tiene nombres, etc.)
            if not issubclass(flow_class, Flow):
                return
            
            if not hasattr(flow_class, "name") or not hasattr(flow_class, "beautiful_name"):
                return
            
            name = flow_class.name
            beautiful_name = flow_class.beautiful_name
            
            # 6. Guardar en el diccionario (database)
            # Nota: reload_flows ya hace el .clear(), así que no hay problema de duplicados
            self.database[name] = FlowModel(
                name=name, 
                beautiful_name=beautiful_name, 
                class_ref=flow_class
            )
            
        except Exception as e:
            print(f"Error cargando flujo desde {py_file.name}: {e}")
            return
        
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
        # 1. Si hay algo corriendo, lo matamos primero
        from src import database
        if database.flow_running:
            database.flow_running.stop()
            database.flow_running = None
        
        # 2. Limpiamos y cargamos
        self.database.clear()
        self.load_flows()
