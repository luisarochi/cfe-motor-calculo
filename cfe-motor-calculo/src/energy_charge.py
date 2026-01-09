"""
Módulo: energy_charge.py
Responsabilidad: Calcula el costo por energía consumida (kWh × tarifa por periodo)
"""

import pandas as pd
from typing import Dict


class EnergyCharge:
    """
    Calcula los cargos por consumo de energía basándose en 
    los periodos tarifarios y las tarifas aplicables.
    """
    
    def __init__(self):
        """Inicializa el calculador de cargos de energía."""
        pass
    
    def calculate(
        self,
        df: pd.DataFrame,
        tariff_rates: Dict[str, float],
        kwh_col: str = 'kWh',
        period_col: str = 'period'
    ) -> Dict:
        """
        Calcula los cargos de energía por periodo.
        
        Args:
            df: DataFrame con datos de consumo y periodo
            tariff_rates: Diccionario con tarifas {'base': X, 'intermedia': Y, 'punta': Z}
            kwh_col: Nombre de la columna con consumo en kWh
            period_col: Nombre de la columna con el periodo
            
        Returns:
            Diccionario con desglose de costos por periodo
        """
        if period_col not in df.columns:
            raise ValueError(f"DataFrame debe tener columna '{period_col}'")
        
        if kwh_col not in df.columns:
            raise ValueError(f"DataFrame debe tener columna '{kwh_col}'")
        
        result = {
            'period_breakdown': {},
            'total_energy_cost': 0.0,
            'total_kwh': 0.0
        }
        
        for period in ['base', 'intermedia', 'punta']:
            period_data = df[df[period_col] == period]
            
            if len(period_data) == 0:
                kwh_consumed = 0.0
                cost = 0.0
            else:
                kwh_consumed = period_data[kwh_col].sum()
                rate = tariff_rates.get(period, 0.0)
                cost = kwh_consumed * rate
            
            result['period_breakdown'][period] = {
                'kwh_consumed': round(kwh_consumed, 2),
                'rate': tariff_rates.get(period, 0.0),
                'cost': round(cost, 2)
            }
            
            result['total_energy_cost'] += cost
            result['total_kwh'] += kwh_consumed
        
        result['total_energy_cost'] = round(result['total_energy_cost'], 2)
        result['total_kwh'] = round(result['total_kwh'], 2)
        
        # Calcular tarifa promedio ponderada
        if result['total_kwh'] > 0:
            result['average_rate'] = round(
                result['total_energy_cost'] / result['total_kwh'], 4
            )
        else:
            result['average_rate'] = 0.0
        
        return result
    
    def calculate_by_month(
        self,
        df: pd.DataFrame,
        tariff_rates_by_month: Dict[str, Dict[str, float]],
        kwh_col: str = 'kWh',
        period_col: str = 'period',
        timestamp_col: str = 'timestamp'
    ) -> Dict[str, Dict]:
        """
        Calcula los cargos de energía mes por mes.
        
        Args:
            df: DataFrame con datos de consumo
            tariff_rates_by_month: Diccionario de tarifas por mes YYYY-MM
            kwh_col: Nombre de la columna con consumo
            period_col: Nombre de la columna con periodo
            timestamp_col: Nombre de la columna con timestamp
            
        Returns:
            Diccionario con cálculos por mes
        """
        if timestamp_col not in df.columns:
            raise ValueError(f"DataFrame debe tener columna '{timestamp_col}'")
        
        # Asegurar que timestamp es datetime
        if not pd.api.types.is_datetime64_any_dtype(df[timestamp_col]):
            df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Crear columna de periodo YYYY-MM
        df['year_month'] = df[timestamp_col].dt.to_period('M').astype(str)
        
        results = {}
        
        for period_key in df['year_month'].unique():
            month_data = df[df['year_month'] == period_key]
            
            if period_key in tariff_rates_by_month:
                tariff_rates = tariff_rates_by_month[period_key]
                results[period_key] = self.calculate(
                    month_data,
                    tariff_rates,
                    kwh_col,
                    period_col
                )
            else:
                results[period_key] = {
                    'error': f'No hay tarifas definidas para {period_key}'
                }
        
        return results
    
    def generate_report(self, calculation_result: Dict) -> str:
        """
        Genera un reporte legible de los cargos de energía.
        
        Args:
            calculation_result: Resultado del cálculo
            
        Returns:
            String con el reporte formateado
        """
        report = []
        report.append("=" * 60)
        report.append("REPORTE DE CARGOS POR ENERGÍA")
        report.append("=" * 60)
        
        for period in ['base', 'intermedia', 'punta']:
            data = calculation_result['period_breakdown'][period]
            report.append(f"\nPeríodo {period.upper()}:")
            report.append(f"  Consumo:  {data['kwh_consumed']:>12,.2f} kWh")
            report.append(f"  Tarifa:   ${data['rate']:>12,.4f}/kWh")
            report.append(f"  Costo:    ${data['cost']:>12,.2f}")
        
        report.append("\n" + "-" * 60)
        report.append(f"TOTAL Consumo:  {calculation_result['total_kwh']:>12,.2f} kWh")
        report.append(f"TOTAL Costo:    ${calculation_result['total_energy_cost']:>12,.2f}")
        report.append(f"Tarifa promedio: ${calculation_result['average_rate']:>11,.4f}/kWh")
        report.append("=" * 60)
        
        return "\n".join(report)


if __name__ == "__main__":
    # Ejemplo de uso
    import numpy as np
    
    # Crear datos de ejemplo
    dates = pd.date_range('2024-01-01', periods=96, freq='15min')
    df = pd.DataFrame({
        'timestamp': dates,
        'kWh': np.random.uniform(200, 300, 96),
        'period': np.random.choice(['base', 'intermedia', 'punta'], 96)
    })
    
    # Tarifas de ejemplo
    tariff_rates = {
        'base': 1.27,
        'intermedia': 2.11,
        'punta': 2.47
    }
    
    # Calcular
    calculator = EnergyCharge()
    result = calculator.calculate(df, tariff_rates)
    
    # Mostrar reporte
    print(calculator.generate_report(result))