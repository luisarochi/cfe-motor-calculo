"""
Módulo: demand_charge.py
Responsabilidad: Calcula los cargos por demanda (kW) según fórmulas CFE
Implementa Acuerdo A/064/2018
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple
import math


class DemandCharge:
    """
    Calcula los cargos por demanda según el esquema GDMTH de CFE.
    Implementa las fórmulas de:
    - Demanda facturable para Distribución
    - Demanda facturable para Capacidad
    """
    
    def __init__(self):
        """Inicializa el calculador de cargos por demanda."""
        pass
    
    def _calculate_demand_from_15min_intervals(
        self,
        df: pd.DataFrame,
        kwh_col: str = 'kWh'
    ) -> float:
        """
        Calcula la demanda máxima en kW a partir de intervalos de 15 minutos.
        
        La demanda se calcula como: kW = kWh / (15/60)
        donde kWh es el consumo en el intervalo de 15 minutos.
        
        Args:
            df: DataFrame con consumo en intervalos de 15 min
            kwh_col: Nombre de la columna con consumo en kWh
            
        Returns:
            Demanda máxima en kW (redondeada hacia arriba)
        """
        # Convertir kWh de 15 minutos a kW
        # kW = kWh / (15/60) = kWh * 4
        df['kW'] = df[kwh_col] * 4
        
        # Obtener la demanda máxima
        max_demand_kw = df['kW'].max()
        
        # Cualquier fracción de kilowatt se toma como kilowatt completo
        return math.ceil(max_demand_kw)
    
    def _calculate_demand_distribution(
        self,
        total_kwh: float,
        days_in_period: int,
        load_factor: float
    ) -> float:
        """
        Calcula la demanda facturable para Distribución según fórmula CFE.
        
        Fórmula: Demanda_Dist = Qmensual / (d * 24 * F.C.)
        
        Args:
            total_kwh: Consumo total mensual (Qmensual)
            days_in_period: Días en el periodo de facturación (d)
            load_factor: Factor de carga (F.C.)
            
        Returns:
            Demanda facturable para distribución en kW (redondeada hacia arriba)
        """
        if days_in_period <= 0 or load_factor <= 0:
            return 0.0
        
        demand_dist = total_kwh / (days_in_period * 24 * load_factor)
        return math.ceil(demand_dist)
    
    def _calculate_demand_capacity(
        self,
        max_demand_punta: float,
        total_kwh: float,
        days_in_period: int,
        load_factor: float
    ) -> float:
        """
        Calcula la demanda facturable para Capacidad según fórmula CFE.
        
        Se toma el mínimo entre:
        1. Demanda máxima en periodo punta (Dmaxpunta)
        2. Qmensual / (d * 24 * F.C.)
        
        Args:
            max_demand_punta: Demanda máxima en periodo punta (kW)
            total_kwh: Consumo total mensual
            days_in_period: Días en el periodo
            load_factor: Factor de carga
            
        Returns:
            Demanda facturable para capacidad en kW (redondeada hacia arriba)
        """
        formula_demand = self._calculate_demand_distribution(
            total_kwh, days_in_period, load_factor
        )
        
        # Tomar el mínimo entre ambos valores
        demand_capacity = min(max_demand_punta, formula_demand)
        return math.ceil(demand_capacity)
    
    def calculate(
        self,
        df: pd.DataFrame,
        tariff_rates: Dict,
        kwh_col: str = 'kWh',
        period_col: str = 'period',
        timestamp_col: str = 'timestamp'
    ) -> Dict:
        """
        Calcula todos los cargos por demanda para un periodo.
        
        Args:
            df: DataFrame con datos de consumo
            tariff_rates: Diccionario con tarifas y factor de carga
            kwh_col: Columna con consumo en kWh
            period_col: Columna con periodo tarifario
            timestamp_col: Columna con timestamp
            
        Returns:
            Diccionario con todos los cargos por demanda
        """
        # Validaciones
        required_cols = [kwh_col, period_col, timestamp_col]
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"DataFrame debe tener columna '{col}'")
        
        # Asegurar que timestamp es datetime
        if not pd.api.types.is_datetime64_any_dtype(df[timestamp_col]):
            df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Obtener parámetros
        total_kwh = df[kwh_col].sum()
        days_in_period = (df[timestamp_col].max() - df[timestamp_col].min()).days + 1
        load_factor = tariff_rates.get('factor_carga', 0.60)
        
        # Calcular demandas máximas
        max_demand_monthly = self._calculate_demand_from_15min_intervals(df, kwh_col)
        
        # Demanda máxima en periodo punta
        df_punta = df[df[period_col] == 'punta']
        if len(df_punta) > 0:
            max_demand_punta = self._calculate_demand_from_15min_intervals(df_punta, kwh_col)
        else:
            # Si no hay periodo punta, usar la fórmula alternativa
            max_demand_punta = self._calculate_demand_distribution(
                total_kwh, days_in_period, load_factor
            )
        
        # Calcular demandas facturables
        demand_distribution = self._calculate_demand_distribution(
            total_kwh, days_in_period, load_factor
        )
        
        demand_capacity = self._calculate_demand_capacity(
            max_demand_punta, total_kwh, days_in_period, load_factor
        )
        
        # Tomar el mínimo para distribución entre demanda medida y calculada
        final_demand_distribution = min(max_demand_monthly, demand_distribution)
        
        # Calcular costos
        rate_distribution = tariff_rates.get('demand', {}).get('distribution', 0.0)
        rate_capacity = tariff_rates.get('demand', {}).get('capacity', 0.0)
        
        cost_distribution = final_demand_distribution * rate_distribution
        cost_capacity = demand_capacity * rate_capacity
        
        total_demand_cost = cost_distribution + cost_capacity
        
        return {
            'max_demand_monthly_kw': round(max_demand_monthly, 2),
            'max_demand_punta_kw': round(max_demand_punta, 2),
            'demand_distribution': {
                'calculated_kw': round(demand_distribution, 2),
                'final_kw': round(final_demand_distribution, 2),
                'rate': rate_distribution,
                'cost': round(cost_distribution, 2)
            },
            'demand_capacity': {
                'calculated_kw': round(demand_capacity, 2),
                'rate': rate_capacity,
                'cost': round(cost_capacity, 2)
            },
            'total_demand_cost': round(total_demand_cost, 2),
            'calculation_parameters': {
                'total_kwh': round(total_kwh, 2),
                'days_in_period': days_in_period,
                'load_factor': load_factor
            }
        }
    
    def calculate_by_month(
        self,
        df: pd.DataFrame,
        tariff_rates_by_month: Dict[str, Dict],
        kwh_col: str = 'kWh',
        period_col: str = 'period',
        timestamp_col: str = 'timestamp'
    ) -> Dict[str, Dict]:
        """
        Calcula los cargos por demanda mes por mes.
        
        Args:
            df: DataFrame con datos de consumo
            tariff_rates_by_month: Tarifas por mes YYYY-MM
            kwh_col: Columna con consumo
            period_col: Columna con periodo
            timestamp_col: Columna con timestamp
            
        Returns:
            Diccionario con cálculos por mes
        """
        # Asegurar que timestamp es datetime
        if not pd.api.types.is_datetime64_any_dtype(df[timestamp_col]):
            df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Crear columna de periodo YYYY-MM
        df['year_month'] = df[timestamp_col].dt.to_period('M').astype(str)
        
        results = {}
        
        for period_key in df['year_month'].unique():
            month_data = df[df['year_month'] == period_key].copy()
            
            if period_key in tariff_rates_by_month:
                tariff_rates = tariff_rates_by_month[period_key]
                results[period_key] = self.calculate(
                    month_data,
                    tariff_rates,
                    kwh_col,
                    period_col,
                    timestamp_col
                )
            else:
                results[period_key] = {
                    'error': f'No hay tarifas definidas para {period_key}'
                }
        
        return results
    
    def generate_report(self, calculation_result: Dict) -> str:
        """
        Genera un reporte legible de los cargos por demanda.
        
        Args:
            calculation_result: Resultado del cálculo
            
        Returns:
            String con el reporte formateado
        """
        report = []
        report.append("=" * 60)
        report.append("REPORTE DE CARGOS POR DEMANDA")
        report.append("=" * 60)
        
        report.append("\nDEMANDAS MEDIDAS:")
        report.append(f"  Demanda máxima mensual:  {calculation_result['max_demand_monthly_kw']:>10,.2f} kW")
        report.append(f"  Demanda máxima en punta: {calculation_result['max_demand_punta_kw']:>10,.2f} kW")
        
        report.append("\nCARGO POR DISTRIBUCIÓN:")
        dist = calculation_result['demand_distribution']
        report.append(f"  Demanda calculada:   {dist['calculated_kw']:>10,.2f} kW")
        report.append(f"  Demanda facturable:  {dist['final_kw']:>10,.2f} kW")
        report.append(f"  Tarifa:              ${dist['rate']:>10,.2f}/kW")
        report.append(f"  Costo:               ${dist['cost']:>10,.2f}")
        
        report.append("\nCARGO POR CAPACIDAD:")
        cap = calculation_result['demand_capacity']
        report.append(f"  Demanda facturable:  {cap['calculated_kw']:>10,.2f} kW")
        report.append(f"  Tarifa:              ${cap['rate']:>10,.2f}/kW")
        report.append(f"  Costo:               ${cap['cost']:>10,.2f}")
        
        report.append("\n" + "-" * 60)
        report.append(f"TOTAL Cargos Demanda:    ${calculation_result['total_demand_cost']:>10,.2f}")
        
        params = calculation_result['calculation_parameters']
        report.append("\nPARÁMETROS DE CÁLCULO:")
        report.append(f"  Consumo total:   {params['total_kwh']:>10,.2f} kWh")
        report.append(f"  Días periodo:    {params['days_in_period']:>10} días")
        report.append(f"  Factor de carga: {params['load_factor']:>10,.2f}")
        report.append("=" * 60)
        
        return "\n".join(report)


if __name__ == "__main__":
    # Ejemplo de uso
    dates = pd.date_range('2024-01-01', periods=2976, freq='15min')  # Enero completo
    np.random.seed(42)
    
    df = pd.DataFrame({
        'timestamp': dates,
        'kWh': np.random.uniform(200, 350, 2976),
        'period': np.random.choice(['base', 'intermedia', 'punta'], 2976, p=[0.3, 0.5, 0.2])
    })
    
    tariff_rates = {
        'demand': {
            'distribution': 64.00,
            'capacity': 432.00
        },
        'factor_carga': 0.60
    }
    
    calculator = DemandCharge()
    result = calculator.calculate(df, tariff_rates)
    
    print(calculator.generate_report(result))