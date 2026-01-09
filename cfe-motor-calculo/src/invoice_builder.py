"""
Módulo: invoice_builder.py
Responsabilidad: Estructura el output final integrando todos los cargos
"""

import pandas as pd
from typing import Dict
from datetime import datetime
import json


class InvoiceBuilder:
    """
    Construye la factura final integrando:
    - Cargos por energía
    - Cargos por demanda
    - Cargos fijos
    """
    
    def __init__(self):
        """Inicializa el constructor de facturas."""
        pass
    
    def build(
        self,
        energy_charges: Dict,
        demand_charges: Dict,
        fixed_charges: Dict,
        period_info: Dict,
        metadata: Dict = None
    ) -> Dict:
        """
        Construye la factura completa integrando todos los componentes.
        
        Args:
            energy_charges: Resultado de EnergyCharge.calculate()
            demand_charges: Resultado de DemandCharge.calculate()
            fixed_charges: Resultado de FixedCharge.calculate()
            period_info: Información del periodo (fechas, región, etc.)
            metadata: Información adicional opcional
            
        Returns:
            Diccionario con la estructura completa de la factura
        """
        # Calcular total
        total_cost = (
            energy_charges.get('total_energy_cost', 0.0) +
            demand_charges.get('total_demand_cost', 0.0) +
            fixed_charges.get('fixed_charge', 0.0)
        )
        
        # Construir desglose por periodo
        period_breakdown = {}
        for period in ['base', 'intermedia', 'punta']:
            period_data = energy_charges['period_breakdown'].get(period, {})
            period_breakdown[period] = {
                'kwh_consumed': period_data.get('kwh_consumed', 0.0),
                'rate': period_data.get('rate', 0.0),
                'cost': period_data.get('cost', 0.0)
            }
        
        # Construir factura
        invoice = {
            'invoice_summary': {
                'total_cost': round(total_cost, 2),
                'energy_cost': energy_charges.get('total_energy_cost', 0.0),
                'demand_cost': demand_charges.get('total_demand_cost', 0.0),
                'fixed_cost': fixed_charges.get('fixed_charge', 0.0),
                'currency': 'MXN'
            },
            'consumption_summary': {
                'total_kwh': energy_charges.get('total_kwh', 0.0),
                'average_rate_kwh': energy_charges.get('average_rate', 0.0),
                'days_in_period': demand_charges.get('calculation_parameters', {}).get('days_in_period', 0),
                'avg_daily_kwh': round(
                    energy_charges.get('total_kwh', 0.0) / 
                    max(demand_charges.get('calculation_parameters', {}).get('days_in_period', 1), 1),
                    2
                )
            },
            'period_breakdown': period_breakdown,
            'demand_summary': {
                'max_demand_monthly_kw': demand_charges.get('max_demand_monthly_kw', 0.0),
                'max_demand_punta_kw': demand_charges.get('max_demand_punta_kw', 0.0),
                'distribution': {
                    'demand_kw': demand_charges.get('demand_distribution', {}).get('final_kw', 0.0),
                    'rate': demand_charges.get('demand_distribution', {}).get('rate', 0.0),
                    'cost': demand_charges.get('demand_distribution', {}).get('cost', 0.0)
                },
                'capacity': {
                    'demand_kw': demand_charges.get('demand_capacity', {}).get('calculated_kw', 0.0),
                    'rate': demand_charges.get('demand_capacity', {}).get('rate', 0.0),
                    'cost': demand_charges.get('demand_capacity', {}).get('cost', 0.0)
                }
            },
            'period_info': period_info,
            'calculation_date': datetime.now().isoformat(),
            'notes': 'Cálculo basado en tarifa GDMTH según normativa CFE'
        }
        
        # Agregar metadata si existe
        if metadata:
            invoice['metadata'] = metadata
        
        return invoice
    
    def build_multi_month(
        self,
        monthly_calculations: Dict[str, Dict],
        metadata: Dict = None
    ) -> Dict:
        """
        Construye un reporte consolidado para múltiples meses.
        
        Args:
            monthly_calculations: Diccionario con cálculos por mes
            metadata: Información adicional
            
        Returns:
            Diccionario con reporte consolidado
        """
        consolidated = {
            'summary': {
                'total_cost': 0.0,
                'total_energy_cost': 0.0,
                'total_demand_cost': 0.0,
                'total_fixed_cost': 0.0,
                'total_kwh': 0.0,
                'months_included': len(monthly_calculations)
            },
            'monthly_detail': {},
            'calculation_date': datetime.now().isoformat()
        }
        
        for month_key, invoice in monthly_calculations.items():
            # Sumar totales
            consolidated['summary']['total_cost'] += invoice['invoice_summary']['total_cost']
            consolidated['summary']['total_energy_cost'] += invoice['invoice_summary']['energy_cost']
            consolidated['summary']['total_demand_cost'] += invoice['invoice_summary']['demand_cost']
            consolidated['summary']['total_fixed_cost'] += invoice['invoice_summary']['fixed_cost']
            consolidated['summary']['total_kwh'] += invoice['consumption_summary']['total_kwh']
            
            # Guardar detalle mensual
            consolidated['monthly_detail'][month_key] = {
                'total_cost': invoice['invoice_summary']['total_cost'],
                'total_kwh': invoice['consumption_summary']['total_kwh'],
                'max_demand_kw': invoice['demand_summary']['max_demand_monthly_kw'],
                'days': invoice['consumption_summary']['days_in_period']
            }
        
        # Redondear totales
        for key in ['total_cost', 'total_energy_cost', 'total_demand_cost', 'total_fixed_cost', 'total_kwh']:
            consolidated['summary'][key] = round(consolidated['summary'][key], 2)
        
        # Calcular promedios
        if consolidated['summary']['total_kwh'] > 0:
            consolidated['summary']['average_rate'] = round(
                consolidated['summary']['total_cost'] / consolidated['summary']['total_kwh'],
                4
            )
        
        if metadata:
            consolidated['metadata'] = metadata
        
        return consolidated
    
    def to_json(self, invoice: Dict, filepath: str = None) -> str:
        """
        Convierte la factura a formato JSON.
        
        Args:
            invoice: Diccionario con la factura
            filepath: Ruta donde guardar el JSON (opcional)
            
        Returns:
            String JSON formateado
        """
        json_str = json.dumps(invoice, indent=2, ensure_ascii=False)
        
        if filepath:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(json_str)
        
        return json_str
    
    def generate_summary_report(self, invoice: Dict) -> str:
        """
        Genera un reporte resumido legible de la factura.
        
        Args:
            invoice: Diccionario con la factura
            
        Returns:
            String con el reporte formateado
        """
        report = []
        report.append("╔" + "═" * 78 + "╗")
        report.append("║" + " " * 26 + "FACTURA CFE - GDMTH" + " " * 33 + "║")
        report.append("╠" + "═" * 78 + "╣")
        
        # Información del periodo
        period = invoice.get('period_info', {})
        report.append(f"║ Periodo: {period.get('start_date', 'N/A')} - {period.get('end_date', 'N/A')}" + " " * (78 - len(f"Periodo: {period.get('start_date', 'N/A')} - {period.get('end_date', 'N/A')}") - 1) + "║")
        report.append(f"║ Región:  {period.get('region', 'N/A'):<66} ║")
        report.append("╠" + "═" * 78 + "╣")
        
        # Resumen de consumo
        cons = invoice['consumption_summary']
        report.append("║ CONSUMO" + " " * 70 + "║")
        report.append(f"║   Total:        {cons['total_kwh']:>15,.2f} kWh" + " " * 44 + "║")
        report.append(f"║   Días:         {cons['days_in_period']:>15} días" + " " * 43 + "║")
        report.append(f"║   Promedio/día: {cons['avg_daily_kwh']:>15,.2f} kWh" + " " * 44 + "║")
        report.append("╠" + "═" * 78 + "╣")
        
        # Desglose por periodo
        report.append("║ DESGLOSE POR PERIODO" + " " * 57 + "║")
        for period_name in ['base', 'intermedia', 'punta']:
            pd = invoice['period_breakdown'][period_name]
            report.append(f"║   {period_name.capitalize():<12} {pd['kwh_consumed']:>12,.2f} kWh  x  ${pd['rate']:>7,.2f}/kWh  =  ${pd['cost']:>12,.2f} ║")
        report.append("╠" + "═" * 78 + "╣")
        
        # Demanda
        dem = invoice['demand_summary']
        report.append("║ DEMANDA" + " " * 70 + "║")
        report.append(f"║   Máxima mensual: {dem['max_demand_monthly_kw']:>10,.2f} kW" + " " * 46 + "║")
        report.append(f"║   Distribución:   {dem['distribution']['demand_kw']:>10,.2f} kW  x  ${dem['distribution']['rate']:>7,.2f}/kW  =  ${dem['distribution']['cost']:>12,.2f} ║")
        report.append(f"║   Capacidad:      {dem['capacity']['demand_kw']:>10,.2f} kW  x  ${dem['capacity']['rate']:>7,.2f}/kW  =  ${dem['capacity']['cost']:>12,.2f} ║")
        report.append("╠" + "═" * 78 + "╣")
        
        # Total
        inv = invoice['invoice_summary']
        report.append("║ RESUMEN FINANCIERO" + " " * 59 + "║")
        report.append(f"║   Cargo por energía:  ${inv['energy_cost']:>15,.2f}" + " " * 43 + "║")
        report.append(f"║   Cargo por demanda:  ${inv['demand_cost']:>15,.2f}" + " " * 43 + "║")
        report.append(f"║   Cargo fijo:         ${inv['fixed_cost']:>15,.2f}" + " " * 43 + "║")
        report.append("╠" + "═" * 78 + "╣")
        report.append(f"║ TOTAL A PAGAR:        ${inv['total_cost']:>15,.2f} {inv['currency']}" + " " * 40 + "║")
        report.append("╚" + "═" * 78 + "╝")
        
        return "\n".join(report)


if __name__ == "__main__":
    # Ejemplo de uso
    energy_charges = {
        'total_energy_cost': 98234.56,
        'total_kwh': 50131.50,
        'average_rate': 1.96,
        'period_breakdown': {
            'base': {'kwh_consumed': 12450.5, 'rate': 1.27, 'cost': 15812.14},
            'intermedia': {'kwh_consumed': 28930.2, 'rate': 2.11, 'cost': 61042.32},
            'punta': {'kwh_consumed': 8750.8, 'rate': 2.47, 'cost': 21614.48}
        }
    }
    
    demand_charges = {
        'max_demand_monthly_kw': 134.5,
        'max_demand_punta_kw': 128.3,
        'total_demand_cost': 58087.89,
        'demand_distribution': {'final_kw': 134.5, 'rate': 64.00, 'cost': 8608.00},
        'demand_capacity': {'calculated_kw': 128.3, 'rate': 432.00, 'cost': 55435.36},
        'calculation_parameters': {'days_in_period': 31}
    }
    
    fixed_charges = {
        'fixed_charge': 467.00
    }
    
    period_info = {
        'start_date': '2024-01-01',
        'end_date': '2024-01-31',
        'region': 'Peninsular',
        'municipality': 'Benito Juárez',
        'state': 'Quintana Roo'
    }
    
    builder = InvoiceBuilder()
    invoice = builder.build(energy_charges, demand_charges, fixed_charges, period_info)
    
    print(builder.generate_summary_report(invoice))