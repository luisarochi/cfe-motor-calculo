"""
Ejemplo simple de uso del Motor de Cálculo CFE
"""

import sys
sys.path.append('..')

from main import CFEMotorCalculus


def ejemplo_basico():
    """
    Ejemplo básico: Calcular la factura de un mes específico.
    """
    print("="*70)
    print("EJEMPLO 1: Cálculo de factura mensual")
    print("="*70)
    
    # 1. Inicializar el motor
    motor = CFEMotorCalculus()
    
    # 2. Cargar los datos de consumo
    motor.load_consumption_data('../data/consumo_ejemplo.csv')
    
    # 3. Configurar la ubicación
    motor.configure(
        state='Quintana Roo',
        municipality='Benito Juárez',  # Cancún
        tariff_scheme='GDMTH'
    )
    
    # 4. Calcular factura de enero 2024
    factura_enero = motor.calculate_monthly_invoice(
        year=2024,
        month=1,
        verbose=True
    )
    
    # 5. Mostrar factura
    motor.print_invoice(factura_enero)
    
    # 6. Exportar a JSON
    motor.export_invoice(factura_enero, '../output/ejemplo_enero_2024.json')
    
    return factura_enero


def ejemplo_periodo_completo():
    """
    Ejemplo avanzado: Calcular facturas para un periodo de 3 meses.
    """
    print("\n\n")
    print("="*70)
    print("EJEMPLO 2: Cálculo consolidado de periodo (Enero-Marzo 2024)")
    print("="*70)
    
    # Inicializar
    motor = CFEMotorCalculus()
    motor.load_consumption_data('../data/consumo_ejemplo.csv')
    motor.configure(
        state='Quintana Roo',
        municipality='Benito Juárez',
        tariff_scheme='GDMTH'
    )
    
    # Calcular periodo completo
    consolidado = motor.calculate_period_invoices(
        start_year=2024,
        start_month=1,
        end_year=2024,
        end_month=3,
        verbose=False  # Menos verboso para múltiples meses
    )
    
    # Mostrar resumen
    print("\n" + "="*70)
    print("RESUMEN CONSOLIDADO - ENERO A MARZO 2024")
    print("="*70)
    
    summary = consolidado['summary']
    print(f"\n📊 Estadísticas del periodo:")
    print(f"   Meses analizados: {summary['months_included']}")
    print(f"   Consumo total:    {summary['total_kwh']:,.2f} kWh")
    print(f"   Tarifa promedio:  ${summary.get('average_rate', 0):,.4f}/kWh")
    
    print(f"\n💰 Desglose de costos:")
    print(f"   Energía:  ${summary['total_energy_cost']:>15,.2f}")
    print(f"   Demanda:  ${summary['total_demand_cost']:>15,.2f}")
    print(f"   Fijo:     ${summary['total_fixed_cost']:>15,.2f}")
    print(f"   {'-'*45}")
    print(f"   TOTAL:    ${summary['total_cost']:>15,.2f} MXN")
    
    print(f"\n📅 Detalle por mes:")
    for mes, datos in consolidado['monthly_detail'].items():
        print(f"   {mes}:  {datos['total_kwh']:>10,.0f} kWh  →  ${datos['total_cost']:>12,.2f}")
    
    # Exportar
    motor.export_invoice(consolidado, '../output/ejemplo_consolidado_2024.json')
    
    return consolidado


def ejemplo_comparativa():
    """
    Ejemplo de análisis: Comparar consumo y costos por mes.
    """
    print("\n\n")
    print("="*70)
    print("EJEMPLO 3: Análisis comparativo mensual")
    print("="*70)
    
    # Inicializar y calcular
    motor = CFEMotorCalculus()
    motor.load_consumption_data('../data/consumo_ejemplo.csv')
    motor.configure(state='Quintana Roo', municipality='Benito Juárez')
    
    consolidado = motor.calculate_period_invoices(
        start_year=2024, start_month=1,
        end_year=2024, end_month=3,
        verbose=False
    )
    
    # Análisis
    print("\n📈 Comparativa mensual:")
    print(f"\n{'Mes':<12} {'kWh':>12} {'Demanda kW':>12} {'Costo Total':>15} {'$/kWh':>10}")
    print("-" * 70)
    
    for mes, factura in consolidado['monthly_invoices'].items():
        consumo = factura['consumption_summary']['total_kwh']
        demanda = factura['demand_summary']['max_demand_monthly_kw']
        costo = factura['invoice_summary']['total_cost']
        tarifa_prom = factura['consumption_summary']['average_rate_kwh']
        
        print(f"{mes:<12} {consumo:>12,.0f} {demanda:>12,.1f} ${costo:>14,.2f} ${tarifa_prom:>9,.4f}")
    
    # Insights
    print("\n💡 Insights:")
    costos_mensuales = [f['invoice_summary']['total_cost'] 
                        for f in consolidado['monthly_invoices'].values()]
    mes_mas_caro = max(consolidado['monthly_invoices'].items(), 
                       key=lambda x: x[1]['invoice_summary']['total_cost'])
    mes_mas_barato = min(consolidado['monthly_invoices'].items(), 
                         key=lambda x: x[1]['invoice_summary']['total_cost'])
    
    print(f"   • Mes más caro:   {mes_mas_caro[0]} - ${mes_mas_caro[1]['invoice_summary']['total_cost']:,.2f}")
    print(f"   • Mes más barato: {mes_mas_barato[0]} - ${mes_mas_barato[1]['invoice_summary']['total_cost']:,.2f}")
    print(f"   • Diferencia:     ${mes_mas_caro[1]['invoice_summary']['total_cost'] - mes_mas_barato[1]['invoice_summary']['total_cost']:,.2f}")
    
    # Análisis por periodo del día
    print(f"\n⏰ Distribución de consumo por periodo horario (promedio):")
    periodos = {'base': 0, 'intermedia': 0, 'punta': 0}
    for factura in consolidado['monthly_invoices'].values():
        for periodo in periodos.keys():
            periodos[periodo] += factura['period_breakdown'][periodo]['kwh_consumed']
    
    total_kwh = sum(periodos.values())
    for periodo, kwh in periodos.items():
        porcentaje = (kwh / total_kwh) * 100 if total_kwh > 0 else 0
        print(f"   • {periodo.capitalize():<12} {kwh:>12,.0f} kWh  ({porcentaje:>5.1f}%)")


if __name__ == "__main__":
    # Ejecutar ejemplos
    try:
        # Ejemplo 1: Un mes
        factura = ejemplo_basico()
        
        # Ejemplo 2: Periodo completo
        consolidado = ejemplo_periodo_completo()
        
        # Ejemplo 3: Análisis comparativo
        ejemplo_comparativa()
        
        print("\n\n" + "="*70)
        print("✅ Todos los ejemplos se ejecutaron correctamente")
        print("="*70)
        print("\n📁 Archivos generados:")
        print("   • output/ejemplo_enero_2024.json")
        print("   • output/ejemplo_consolidado_2024.json")
        print("\n")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()