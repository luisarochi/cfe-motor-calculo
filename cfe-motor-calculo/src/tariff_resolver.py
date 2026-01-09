"""
Módulo: tariff_resolver.py
Responsabilidad: Mapea municipio → división → tarifa → región
"""

import json
from pathlib import Path
from typing import Dict, Optional


class TariffResolver:
    """
    Resuelve la región tarifaria y las tarifas aplicables basándose en ubicación y fecha.
    """
    
    def __init__(self, config_path: str = "config/tariff_config.json"):
        """
        Inicializa el TariffResolver con el archivo de configuración.
        
        Args:
            config_path: Ruta al archivo JSON de configuración de tarifas
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        
    def _load_config(self) -> Dict:
        """Carga la configuración de tarifas desde el archivo JSON."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Archivo de configuración no encontrado: {self.config_path}"
            )
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Error al parsear el archivo de configuración: {e}"
            )
    
    def get_region(self, state: str, municipality: Optional[str] = None) -> str:
        """
        Determina la región tarifaria basándose en el estado y municipio.
        
        Args:
            state: Nombre del estado
            municipality: Nombre del municipio (opcional)
            
        Returns:
            Nombre de la región tarifaria
            
        Raises:
            ValueError: Si no se encuentra la región para la ubicación dada
        """
        regions = self.config.get('regions', {})
        
        for region_name, region_data in regions.items():
            if state in region_data.get('states', []):
                if municipality:
                    municipalities = region_data.get('municipalities', {}).get(state, [])
                    if municipality in municipalities:
                        return region_name
                else:
                    return region_name
        
        raise ValueError(
            f"No se encontró región para estado='{state}', municipio='{municipality}'"
        )
    
    def get_tariff_rates(
        self, 
        tariff_scheme: str,
        region: str,
        year: int,
        month: int
    ) -> Dict:
        """
        Obtiene las tarifas aplicables para un esquema, región y periodo dados.
        
        Args:
            tariff_scheme: Esquema tarifario (ej: 'GDMTH')
            region: Región tarifaria
            year: Año
            month: Mes (1-12)
            
        Returns:
            Diccionario con las tarifas aplicables
            
        Raises:
            ValueError: Si no se encuentran tarifas para los parámetros dados
        """
        month_str = f"{month:02d}"
        year_str = str(year)
        
        try:
            tariffs = self.config['tariffs'][tariff_scheme][region][year_str][month_str]
            return tariffs
        except KeyError as e:
            raise ValueError(
                f"No se encontraron tarifas para: "
                f"esquema={tariff_scheme}, región={region}, "
                f"año={year}, mes={month}. Error: {e}"
            )
    
    def get_all_tariffs_for_period(
        self,
        tariff_scheme: str,
        region: str,
        start_year: int,
        start_month: int,
        end_year: int,
        end_month: int
    ) -> Dict[str, Dict]:
        """
        Obtiene todas las tarifas para un rango de meses.
        
        Args:
            tariff_scheme: Esquema tarifario
            region: Región tarifaria
            start_year: Año de inicio
            start_month: Mes de inicio
            end_year: Año de fin
            end_month: Mes de fin
            
        Returns:
            Diccionario con tarifas por periodo YYYY-MM
        """
        tariffs = {}
        
        current_year = start_year
        current_month = start_month
        
        while (current_year < end_year) or (current_year == end_year and current_month <= end_month):
            period_key = f"{current_year}-{current_month:02d}"
            try:
                tariffs[period_key] = self.get_tariff_rates(
                    tariff_scheme, region, current_year, current_month
                )
            except ValueError:
                # Si no hay tarifa para este mes, continuar
                pass
            
            # Avanzar al siguiente mes
            current_month += 1
            if current_month > 12:
                current_month = 1
                current_year += 1
        
        return tariffs
    
    def get_holidays(self, year: int) -> list:
        """
        Obtiene la lista de días festivos para un año dado.
        
        Args:
            year: Año
            
        Returns:
            Lista de fechas en formato 'YYYY-MM-DD'
        """
        year_str = str(year)
        return self.config.get('holidays', {}).get(year_str, [])
    
    def validate_configuration(self) -> Dict[str, bool]:
        """
        Valida que la configuración tenga todos los campos requeridos.
        
        Returns:
            Diccionario con resultados de validación
        """
        validation = {
            'regions_defined': 'regions' in self.config,
            'tariffs_defined': 'tariffs' in self.config,
            'periods_defined': 'periods' in self.config,
            'holidays_defined': 'holidays' in self.config
        }
        
        validation['is_valid'] = all(validation.values())
        
        return validation


if __name__ == "__main__":
    # Ejemplo de uso
    resolver = TariffResolver()
    
    # Validar configuración
    validation = resolver.validate_configuration()
    print(f"Configuración válida: {validation['is_valid']}")
    
    # Obtener región
    region = resolver.get_region(state="Quintana Roo", municipality="Benito Juárez")
    print(f"Región: {region}")
    
    # Obtener tarifas para enero 2024
    tariffs_jan = resolver.get_tariff_rates(
        tariff_scheme="GDMTH",
        region=region,
        year=2024,
        month=1
    )
    print(f"\nTarifas Enero 2024:")
    print(f"  Base: ${tariffs_jan['energy']['base']:.2f}/kWh")
    print(f"  Intermedia: ${tariffs_jan['energy']['intermedia']:.2f}/kWh")
    print(f"  Punta: ${tariffs_jan['energy']['punta']:.2f}/kWh")