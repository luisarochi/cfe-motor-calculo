"""
Motor de Cálculo CFE - Tarifa GDMTH
Archivo principal que integra todos los módulos
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Optional
import json

from src.tariff_resolver import TariffResolver
from src.period_resolver import PeriodResolver
from src.energy_charge import EnergyCharge
from src.demand_charge import DemandCharge
from src.fixed_charge import FixedCharge
from src.invoice_builder import InvoiceBuilder


class CFEMotorCalculus:
    """
    Motor principal de cálculo de facturación CFE.
    Integra todos los componentes del sistema.
    """
    
    def __init__(self, config_path: str = "config/tariff_config.json"):
        """
        Inicializa el motor de cálculo.
        
        Args:
            config_path: Ruta al archivo de configuración
        """
        self.config_path = config_path
        
        # Inicializar módulos
        self.tariff_resolver = TariffResolver(config_path)
        self.period_resolver = PeriodResolver(config_path)
        self.energy_charge = EnergyCharge()
        self.demand_charge = DemandCharge()
        self.fixed_charge = FixedCharge()
        self.invoice_builder = InvoiceBuilder()
        
        # Datos y configuración
        self.df = None
        self.config = {
            'state': None,
            'municipality': None,
            'tariff_scheme': 'GDMTH',
            'region': None
        }
    
    def load_consumption_data(
        self, 
        filepath: str,
        timestamp_col: str = None,
        kwh_col: str = None
    ) -> pd.DataFrame:
        """
        Carga los datos de consumo desde un archivo CSV.
        
        Args:
            filepath: Ruta al archivo CSV
            timestamp_col: Nombre de la columna de timestamp (si no se especifica, usa la primera)
            kwh_col: Nombre de la columna de kWh (si no se especifica, usa la segunda)
            
        Returns:
            DataFrame con los datos cargados
        """
        print(f"Cargando datos de consumo desde: {filepath}")
        
        # Leer CSV
        df = pd.read_csv(filepath)
        
        # Si no se especifican nombres de columnas, usar las primeras dos
        if timestamp_col is None or kwh_col is None:
            cols = df.columns.tolist()
            if len(cols) < 2:
                raise ValueError("El CSV debe tener al menos 2 columnas")
            timestamp_col = cols[0]
            kwh_col = cols[1]
        
        # Renombrar columnas a nombres estándar
        df = df.rename(columns={
            timestamp_col: 'timestamp',
            kwh_col: 'kWh'
        })
        
        # Convertir timestamp
        df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
        
        # Validar que kWh sea numérico
        df['kWh'] = pd.to_numeric(df['kWh'], errors='coerce')
        
        # Eliminar filas con valores nulos
        df = df.dropna()
        
        self.df = df
        
        print(f"✓ Datos cargados: {len(df)} registros")
        print(f"  Rango: {df['timestamp'].min()} - {df['timestamp'].max()}")
        print(f"  Consumo total: {df['kWh'].sum():,.2f} kWh")
        
        return df
    
    def configure(
        self,
        state: str,
        municipality: str = None,
        tariff_scheme: str = 'GDMTH'
    ):
        """
        Configura los parámetros de ubicación y esquema tarifario.
        
        Args:
            state: Estado
            municipality: Municipio
            tariff_scheme: Esquema tarifario
        """
        self.config['state'] = state
        self.config['municipality'] = municipality
        self.config['tariff_scheme'] = tariff_scheme
        
        # Resolver región
        self.config['region'] = self.tariff_resolver.get_region(state, municipality)
        
        print(f"\n✓ Configuración establecida:")
        print(f"  Estado: {state}")
        print(f"  Municipio: {municipality}")
        print(f"  Esquema tarifario: {tariff_scheme}")
        print(f"  Región: {self.config['region']}")
    
    def calculate_monthly_invoice(
        self,
        year: int,
        month: int,
        verbose: bool = True
    ) -> Dict:
        """
        Calcula la factura para un mes específico.
        
        Args:
            year: Año
            month: Mes (1-12)
            verbose: Si True, imprime progreso
            
        Returns:
            Diccionario con la factura completa
        """
        if self.df is None:
            raise ValueError("Debe cargar los datos de consumo primero con load_consumption_data()")
        
        if self.config['region'] is None:
            raise ValueError("Debe configurar la ubicación primero con configure()")
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"CALCULANDO FACTURA: {year}-{month:02d}")
            print(f"{'='*60}")
        
        # Filtrar datos del mes
        df_month = self.df[
            (self.df['timestamp'].dt.year == year) &
            (self.df['timestamp'].dt.month == month)
        ].copy()
        
        if len(df_month) == 0:
            raise ValueError(f"No hay datos para {year}-{month:02d}")
        
        if verbose:
            print(f"✓ Datos del mes: {len(df_month)} registros")
        
        # Paso 1: Clasificar periodos tarifarios
        if verbose:
            print("  Clasificando periodos tarifarios...")
        df_month = self.period_resolver.classify_series(
            df_month, 
            'timestamp', 
            self.config['region']
        )
        
        # Paso 2: Obtener tarifas
        tariff_rates = self.tariff_resolver.get_tariff_rates(
            self.config['tariff_scheme'],
            self.config['region'],
            year,
            month
        )
        
        # Paso 3: Calcular cargos por energía
        if verbose:
            print("  Calculando cargos por energía...")
        energy_charges = self.energy_charge.calculate(
            df_month,
            tariff_rates['energy']
        )
        
        # Paso 4: Calcular cargos por demanda
        if verbose:
            print("  Calculando cargos por demanda...")
        demand_charges = self.demand_charge.calculate(
            df_month,
            tariff_rates
        )
        
        # Paso 5: Calcular cargo fijo
        fixed_charges = self.fixed_charge.calculate(tariff_rates)
        
        # Paso 6: Construir factura
        period_info = {
            'start_date': df_month['timestamp'].min().strftime('%Y-%m-%d'),
            'end_date': df_month['timestamp'].max().strftime('%Y-%m-%d'),
            'year': year,
            'month': month,
            'region': self.config['region'],
            'state': self.config['state'],
            'municipality': self.config['municipality'],
            'tariff_scheme': self.config['tariff_scheme']
        }
        
        invoice = self.invoice_builder.build(
            energy_charges,
            demand_charges,
            fixed_charges,
            period_info
        )
        
        if verbose:
            print(f"✓ Factura calculada")
            print(f"  Total: ${invoice['invoice_summary']['total_cost']:,.2f} MXN")
        
        return invoice
    
    def calculate_period_invoices(
        self,
        start_year: int,
        start_month: int,
        end_year: int,
        end_month: int,
        verbose: bool = True
    ) -> Dict:
        """
        Calcula facturas para un rango de meses.
        
        Args:
            start_year: Año de inicio
            start_month: Mes de inicio
            end_year: Año de fin
            end_month: Mes de fin
            verbose: Si True, imprime progreso
            
        Returns:
            Diccionario consolidado con todas las facturas
        """
        monthly_invoices = {}
        
        current_year = start_year
        current_month = start_month
        
        while (current_year < end_year) or (current_year == end_year and current_month <= end_month):
            try:
                invoice = self.calculate_monthly_invoice(
                    current_year,
                    current_month,
                    verbose=verbose
                )
                period_key = f"{current_year}-{current_month:02d}"
                monthly_invoices[period_key] = invoice
            except ValueError as e:
                if verbose:
                    print(f"  ⚠ Saltando {current_year}-{current_month:02d}: {e}")
            
            # Avanzar al siguiente mes
            current_month += 1
            if current_month > 12:
                current_month = 1
                current_year += 1
        
        # Construir reporte consolidado
        metadata = {
            'state': self.config['state'],
            'municipality': self.config['municipality'],
            'region': self.config['region'],
            'tariff_scheme': self.config['tariff_scheme']
        }
        
        consolidated = self.invoice_builder.build_multi_month(
            monthly_invoices,
            metadata
        )
        
        consolidated['monthly_invoices'] = monthly_invoices
        
        return consolidated
    
    def print_invoice(self, invoice: Dict):
        """
        Imprime una factura en formato legible.
        
        Args:
            invoice: Diccionario con la factura
        """
        print("\n" + self.invoice_builder.generate_summary_report(invoice))
    
    def export_invoice(self, invoice: Dict, filepath: str):
        """
        Exporta una factura a un archivo JSON.
        
        Args:
            invoice: Diccionario con la factura
            filepath: Ruta donde guardar
        """
        self.invoice_builder.to_json(invoice, filepath)
        print(f"✓ Factura exportada a: {filepath}")


def main():
    """
    Función principal de ejemplo.
    """
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "MOTOR DE CÁLCULO CFE - GDMTH" + " " * 30 + "║")
    print("╚" + "═" * 78 + "╝")
    
    # Inicializar motor
    motor = CFEMotorCalculus()
    
    # Cargar datos
    motor.load_consumption_data('data/consumo_ejemplo.csv')
    
    # Configurar ubicación
    motor.configure(
        state='Quintana Roo',
        municipality='Benito Juárez',
        tariff_scheme='GDMTH'
    )
    
    # Calcular facturas para enero-marzo 2024
    print(f"\n{'='*60}")
    print("CALCULANDO PERIODO COMPLETO: ENERO - MARZO 2024")
    print(f"{'='*60}")
    
    consolidated = motor.calculate_period_invoices(
        start_year=2024,
        start_month=1,
        end_year=2024,
        end_month=3,
        verbose=True
    )
    
    # Mostrar resumen consolidado
    print(f"\n{'='*60}")
    print("RESUMEN CONSOLIDADO")
    print(f"{'='*60}")
    summary = consolidated['summary']
    print(f"Periodo: Enero - Marzo 2024")
    print(f"Meses incluidos: {summary['months_included']}")
    print(f"\nConsumo total: {summary['total_kwh']:,.2f} kWh")
    print(f"\nCargos:")
    print(f"  Energía:  ${summary['total_energy_cost']:>15,.2f}")
    print(f"  Demanda:  ${summary['total_demand_cost']:>15,.2f}")
    print(f"  Fijo:     ${summary['total_fixed_cost']:>15,.2f}")
    print(f"  {'─'*40}")
    print(f"  TOTAL:    ${summary['total_cost']:>15,.2f} MXN")
    print(f"\nTarifa promedio: ${summary.get('average_rate', 0):,.4f}/kWh")
    
    print(f"\n{'='*60}")
    print("DETALLE MENSUAL")
    print(f"{'='*60}")
    for month_key, details in consolidated['monthly_detail'].items():
        print(f"\n{month_key}:")
        print(f"  Consumo: {details['total_kwh']:>10,.2f} kWh")
        print(f"  Demanda: {details['max_demand_kw']:>10,.2f} kW")
        print(f"  Costo:   ${details['total_cost']:>10,.2f}")
    
    # Mostrar factura de enero con formato completo
    print(f"\n{'='*60}")
    print("FACTURA DETALLADA - ENERO 2024")
    print(f"{'='*60}")
    motor.print_invoice(consolidated['monthly_invoices']['2024-01'])
    
    # Exportar resultados
    print(f"\n{'='*60}")
    print("EXPORTANDO RESULTADOS")
    print(f"{'='*60}")
    motor.export_invoice(consolidated, 'output/consolidated_invoice.json')
    motor.export_invoice(consolidated['monthly_invoices']['2024-01'], 'output/invoice_2024_01.json')
    motor.export_invoice(consolidated['monthly_invoices']['2024-02'], 'output/invoice_2024_02.json')
    motor.export_invoice(consolidated['monthly_invoices']['2024-03'], 'output/invoice_2024_03.json')
    
    print(f"\n{'='*60}")
    print("✓ PROCESO COMPLETADO")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()