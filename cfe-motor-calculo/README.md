# Motor de Cálculo CFE - Tarifa GDMTH

Motor local de cálculo para determinar costos de facturación CFE bajo el esquema tarifario GDMTH (Gran Demanda Media Tensión Horaria).

## 📋 Descripción

Este motor calcula el costo mensual que habría cobrado la CFE para un perfil de consumo dado, considerando:
- Periodos tarifarios (Base, Intermedio, Punta)
- Cargos por energía consumida (kWh)
- Cargos por demanda (kW)
- Cargos fijos mensuales
- Estacionalidad según región

**Versión:** 1.0.0  
**Región soportada:** Peninsular (Cancún, Quintana Roo)  
**Periodo de análisis:** Enero-Marzo 2024

## 🎯 Objetivo

Dado un perfil de consumo cada 15 minutos, una ubicación y una fecha, calcular el costo mensual real de CFE incluyendo breakdown por periodo tarifario y cargos aplicables.

## 🏗️ Estructura del Proyecto

```
cfe-motor-calculo/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── tariff_config.json
├── src/
│   ├── __init__.py
│   ├── tariff_resolver.py
│   ├── period_resolver.py
│   ├── energy_charge.py
│   ├── demand_charge.py
│   ├── fixed_charge.py
│   └── invoice_builder.py
├── data/
│   ├── consumo_ejemplo.csv
│   └── README.md
├── tests/
│   ├── __init__.py
│   └── test_motor.py
├── examples/
│   └── ejemplo_calculo.py
└── main.py
```

## 📥 Input Esperado

```json
{
  "municipality_id": "Benito Juárez",
  "state": "Quintana Roo",
  "tariff_scheme": "GDMTH",
  "region": "Peninsular",
  "start_date": "2024-01-01",
  "end_date": "2024-01-31",
  "demand_window": "15min",
  "series_15min": [
    {"timestamp": "2024-01-01 00:00:00+00:00", "kWh": 249.85}
  ]
}
```

## 📤 Output Esperado

```json
{
  "total_cost": 156789.45,
  "energy_cost": 98234.56,
  "fixed_cost": 467.00,
  "demand_cost": 58087.89,
  "period_breakdown": {
    "base": {
      "kwh_consumed": 12450.5,
      "cost": 15812.14,
      "avg_rate": 1.27
    },
    "intermedia": {
      "kwh_consumed": 28930.2,
      "cost": 61042.32,
      "avg_rate": 2.11
    },
    "punta": {
      "kwh_consumed": 8750.8,
      "cost": 21614.48,
      "avg_rate": 2.47
    }
  },
  "demand_peak_kw": 134.5,
  "demand_distribution": {
    "max_demand_monthly": 134.5,
    "max_demand_punta": 128.3,
    "charge_distribution": 8608.00,
    "charge_capacity": 55435.36
  },
  "consumption_summary": {
    "total_kwh": 50131.5,
    "days_in_period": 31,
    "avg_daily_kwh": 1617.15
  },
  "notes": "Cálculo basado en tarifa GDMTH Región Peninsular - Enero 2024"
}
```

## 🔧 Instalación

```bash
# Clonar el repositorio
git clone https://github.com/tu-usuario/cfe-motor-calculo.git
cd cfe-motor-calculo

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt
```

## 🚀 Uso

### Uso Básico

```python
from main import CFEMotorCalculus

# Cargar datos de consumo
motor = CFEMotorCalculus()
motor.load_consumption_data('data/consumo_ejemplo.csv')

# Configurar parámetros
motor.configure(
    municipality="Benito Juárez",
    state="Quintana Roo",
    tariff_scheme="GDMTH",
    region="Peninsular"
)

# Calcular factura mensual
resultado = motor.calculate_monthly_invoice(
    year=2024,
    month=1
)

# Mostrar resultados
motor.print_invoice(resultado)
```

### Ejemplo Completo

Ver `examples/ejemplo_calculo.py` para un ejemplo completo con visualizaciones.

## 📐 Reglas Implementadas

### Periodos Tarifarios
✅ Región Peninsular con estacionalidad  
✅ Periodos Base, Intermedio y Punta  
✅ Horarios diferenciados por temporada  
✅ Días festivos según Ley Federal del Trabajo

### Cargos por Energía
✅ Tarifas diferenciadas por periodo horario  
✅ Agregación automática mensual  
✅ Histórico de tarifas 2024

### Cargos por Demanda
✅ Demanda máxima en intervalos de 15 min  
✅ Demanda facturable (Distribución)  
✅ Demanda facturable (Capacidad)  
✅ Fórmulas según Acuerdo A/064/2018

### Cargos Fijos
✅ Cargo mensual por operación del suministrador

## 📊 Datos de Ejemplo

El archivo `data/consumo_ejemplo.csv` contiene 8,735 registros de consumo eléctrico cada 15 minutos correspondientes a:
- Enero 2024: 2,976 registros
- Febrero 2024: 2,784 registros  
- Marzo 2024: 2,975 registros

## 🧪 Testing

```bash
# Ejecutar todos los tests
python -m pytest tests/

# Ejecutar tests con cobertura
python -m pytest --cov=src tests/
```

## 📚 Fuente Normativa

- [Tarifa GDMTH - CFE Oficial](https://app.cfe.mx/Aplicaciones/CCFE/Tarifas/TarifasCRENegocio/Tarifas/GranDemandaMTH.aspx)
- Acuerdo A/158/2024 - CRE
- Acuerdo A/064/2018 - Demanda Facturable

## 🛠️ Tecnologías

- Python 3.8+
- pandas - Manejo de series temporales
- numpy - Cálculos numéricos
- datetime - Manejo de fechas

## 📝 Módulos

### `tariff_resolver.py`
Mapea municipio → división → tarifa → región

### `period_resolver.py`
Determina periodo tarifario (base/intermedio/punta) para cada timestamp

### `energy_charge.py`
Calcula kWh × tarifa por periodo

### `demand_charge.py`
Detecta demanda máxima y calcula cargos de Distribución y Capacidad

### `fixed_charge.py`
Aplica cargo fijo mensual

### `invoice_builder.py`
Estructura el output final del cálculo

## 🔄 Roadmap

- [ ] v1.1: Soporte para múltiples regiones
- [ ] v1.2: API REST
- [ ] v1.3: Factor de potencia
- [ ] v1.4: Interfaz web
- [ ] v2.0: Comparativa con generación solar

## 👥 Contribuciones

Las contribuciones son bienvenidas. Por favor:
1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT.

## 📧 Contacto

Proyecto desarrollado para análisis de tarifas eléctricas CFE.

---

**Nota:** Este motor es una herramienta de cálculo independiente y no está afiliado con CFE. Los resultados son aproximaciones basadas en tarifas públicas oficiales.