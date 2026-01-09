"""
Módulo: fixed_charge.py
Responsabilidad: Aplica el cargo fijo mensual por operación del suministrador
"""

from typing import Dict


class FixedCharge:
    """
    Calcula el cargo fijo mensual según la tarifa aplicable.
    
    El cargo fijo corresponde al mínimo mensual que resulta de aplicar 
    el cargo por la operación del Suministrador de Servicios Básicos.
    """
    
    def __init__(self):
        """Inicializa el calculador de cargo fijo."""
        pass
    
    def calculate(self, tariff_rates: Dict) -> Dict:
        """
        Calcula el cargo fijo mensual.
        
        Args:
            tariff_rates: Diccionario con las tarifas, debe incluir 'fixed_charge'
            
        Returns:
            Diccionario con el cargo fijo
        """
        fixed_charge = tariff_rates.get('fixed_charge', 0.0)
        
        return {
            'fixed_charge': round(fixed_charge, 2),
            'description': 'Cargo por operación del Suministrador de Servicios Básicos'
        }
    
    def calculate_by_month(
        self,
        tariff_rates_by_month: Dict[str, Dict]
    ) -> Dict[str, Dict]:
        """
        Calcula el cargo fijo para múltiples meses.
        
        Args:
            tariff_rates_by_month: Diccionario de tarifas por mes YYYY-MM
            
        Returns:
            Diccionario con cargos fijos por mes
        """
        results = {}
        
        for period_key, tariff_rates in tariff_rates_by_month.items():
            results[period_key] = self.calculate(tariff_rates)
        
        return results
    
    def generate_report(self, calculation_result: Dict) -> str:
        """
        Genera un reporte legible del cargo fijo.
        
        Args:
            calculation_result: Resultado del cálculo
            
        Returns:
            String con el reporte formateado
        """
        report = []
        report.append("=" * 60)
        report.append("CARGO FIJO MENSUAL")
        report.append("=" * 60)
        report.append(f"\n{calculation_result['description']}")
        report.append(f"\nMonto: ${calculation_result['fixed_charge']:>10,.2f}")
        report.append("=" * 60)
        
        return "\n".join(report)


if __name__ == "__main__":
    # Ejemplo de uso
    tariff_rates = {
        'fixed_charge': 467.00
    }
    
    calculator = FixedCharge()
    result = calculator.calculate(tariff_rates)
    
    print(calculator.generate_report(result))