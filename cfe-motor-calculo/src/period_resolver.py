"""
Módulo: period_resolver.py
Responsabilidad: Determina el periodo tarifario (base/intermedio/punta) para cada timestamp
"""

import json
from datetime import datetime, time
from pathlib import Path
from typing import Dict, List, Literal
import pandas as pd


Period = Literal['base', 'intermedia', 'punta']


class PeriodResolver:
    """
    Determina el periodo tarifario (base, intermedio, punta) para cada timestamp
    basándose en la región, temporada y tipo de día.
    """
    
    def __init__(self, config_path: str = "config/tariff_config.json"):
        """
        Inicializa el PeriodResolver.
        
        Args:
            config_path: Ruta al archivo de configuración
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.holidays = set()
        
    def _load_config(self) -> Dict:
        """Carga la configuración desde el archivo JSON."""
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def load_holidays(self, year: int):
        """
        Carga los días festivos para un año dado.
        
        Args:
            year: Año para el cual cargar festivos
        """
        year_str = str(year)
        holidays_list = self.config.get('holidays', {}).get(year_str, [])
        self.holidays = {pd.Timestamp(d).tz_localize('UTC') for d in holidays_list}
    
    def _get_season(self, date: pd.Timestamp) -> str:
        """
        Determina la temporada (winter/summer) para una fecha dada.
        
        Para región Peninsular:
        - Winter: Último domingo de octubre - Sábado antes del primer domingo de abril
        - Summer: Primer domingo de abril - Sábado antes del último domingo de octubre
        
        Args:
            date: Fecha a evaluar
            
        Returns:
            'winter' o 'summer'
        """
        year = date.year
        
        # Encontrar primer domingo de abril
        first_april = pd.Timestamp(year=year, month=4, day=1)
        days_until_sunday = (6 - first_april.weekday()) % 7
        first_sunday_april = first_april + pd.Timedelta(days=days_until_sunday)
        
        # Encontrar último domingo de octubre
        last_october = pd.Timestamp(year=year, month=10, day=31)
        days_back_to_sunday = (last_october.weekday() + 1) % 7
        last_sunday_october = last_october - pd.Timedelta(days=days_back_to_sunday)
        
        # CORRECCIÓN: Si el timestamp tiene zona horaria, añadir UTC a las fechas de comparación
        if date.tz is not None:
            first_sunday_april = first_sunday_april.tz_localize('UTC')
            last_sunday_october = last_sunday_october.tz_localize('UTC')
        
        # Determinar temporada
        if date >= first_sunday_april and date < last_sunday_october:
            return 'summer'
        else:
            return 'winter'
    
    def _get_day_type(self, date: pd.Timestamp) -> str:
        """
        Determina el tipo de día (weekday/saturday/sunday/holiday).
        
        Args:
            date: Fecha a evaluar
            
        Returns:
            'weekday', 'saturday', 'sunday', o 'holiday'
        """
        date_only = date.normalize()
        
        if date_only in self.holidays:
            return 'sunday'  # Los festivos se tratan como domingos
        
        weekday = date.weekday()
        if weekday == 5:  # Saturday
            return 'saturday'
        elif weekday == 6:  # Sunday
            return 'sunday'
        else:
            return 'weekday'
    
    def _time_in_ranges(self, time_obj: time, ranges: List[str]) -> bool:
        """
        Verifica si un tiempo está dentro de alguno de los rangos dados.
        
        Args:
            time_obj: Objeto time a verificar
            ranges: Lista de rangos en formato 'HH:MM-HH:MM'
            
        Returns:
            True si el tiempo está en alguno de los rangos
        """
        for range_str in ranges:
            start_str, end_str = range_str.split('-')
            start_time = time.fromisoformat(start_str)
            
            # Manejar el caso especial de 23:59 como fin de día
            if end_str == "23:59":
                end_time = time(23, 59, 59)
            else:
                end_time = time.fromisoformat(end_str)
            
            # Si es el mismo tiempo, considerar que está en el rango
            if start_time == end_time:
                if time_obj == start_time:
                    return True
                continue
            
            if start_time <= end_time:
                if start_time <= time_obj <= end_time:
                    return True
            else:
                # Rango que cruza medianoche
                if time_obj >= start_time or time_obj <= end_time:
                    return True
        
        return False
    
    def get_period(self, timestamp: pd.Timestamp, region: str = 'Peninsular') -> Period:
        """
        Determina el periodo tarifario para un timestamp dado.
        
        Args:
            timestamp: Timestamp a evaluar
            region: Región tarifaria
            
        Returns:
            Periodo: 'base', 'intermedia', o 'punta'
        """
        season = self._get_season(timestamp)
        day_type = self._get_day_type(timestamp)
        time_obj = timestamp.time()
        
        # Obtener configuración de periodos
        try:
            schedule = self.config['periods'][region][season]['schedule'][day_type]
        except KeyError:
            raise ValueError(
                f"No se encontró configuración para región={region}, "
                f"temporada={season}, tipo_día={day_type}"
            )
        
        # Verificar en qué periodo cae el timestamp
        for period in ['punta', 'intermedia', 'base']:
            ranges = schedule.get(period, [])
            if ranges and self._time_in_ranges(time_obj, ranges):
                return period
        
        # Si no se encuentra, asumir base como default
        return 'base'
    
    def classify_series(
        self, 
        df: pd.DataFrame,
        timestamp_col: str = 'timestamp',
        region: str = 'Peninsular'
    ) -> pd.DataFrame:
        """
        Clasifica una serie completa de timestamps en sus periodos tarifarios.
        
        Args:
            df: DataFrame con timestamps
            timestamp_col: Nombre de la columna de timestamps
            region: Región tarifaria
            
        Returns:
            DataFrame con columna adicional 'period'
        """
        # Asegurar que la columna es timestamp
        if not pd.api.types.is_datetime64_any_dtype(df[timestamp_col]):
            df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Cargar festivos para el año
        years = df[timestamp_col].dt.year.unique()
        for year in years:
            self.load_holidays(year)
        
        # Clasificar cada timestamp
        df['period'] = df[timestamp_col].apply(
            lambda ts: self.get_period(ts, region)
        )
        
        return df
    
    def get_period_summary(
        self, 
        df: pd.DataFrame, 
        value_col: str = 'kWh'
    ) -> Dict[str, Dict]:
        """
        Genera un resumen de consumo por periodo.
        
        Args:
            df: DataFrame con columnas 'period' y value_col
            value_col: Nombre de la columna con valores a sumar
            
        Returns:
            Diccionario con estadísticas por periodo
        """
        if 'period' not in df.columns:
            raise ValueError("El DataFrame debe tener una columna 'period'")
        
        summary = {}
        for period in ['base', 'intermedia', 'punta']:
            period_data = df[df['period'] == period]
            summary[period] = {
                'total_kwh': period_data[value_col].sum(),
                'avg_kwh': period_data[value_col].mean(),
                'max_kwh': period_data[value_col].max(),
                'count': len(period_data)
            }
        
        return summary


if __name__ == "__main__":
    # Ejemplo de uso
    resolver = PeriodResolver()
    
    # Test con algunas fechas
    test_dates = [
        pd.Timestamp("2024-01-15 10:30:00", tz='UTC'),
        pd.Timestamp("2024-01-15 20:30:00", tz='UTC'),
        pd.Timestamp("2024-01-15 02:00:00", tz='UTC'),
        pd.Timestamp("2024-01-20 14:00:00", tz='UTC'),
        pd.Timestamp("2024-01-21 10:00:00", tz='UTC'),
    ]
    
    resolver.load_holidays(2024)
    
    print("Clasificación de periodos:")
    for ts in test_dates:
        period = resolver.get_period(ts)
        season = resolver._get_season(ts)
        day_type = resolver._get_day_type(ts)
        print(f"{ts} -> {period:10s} (temporada: {season}, tipo: {day_type})")