# Índice de riesgo: qué significa y con qué umbrales decide

**Fecha de medición:** 2026-09-26
**Dimensión:** D6 · Soporte a la decisión (y operación del modelo de D3)
**Artefacto:** `xgboost-is_attack_ip-scale_pos_weight-freq-1.1.0`
**Comando:**

```bash
python -m research.ml.evaluate_served --operating-point --csv research/data/raw/rba/rba-dataset.csv --nrows 1000000 --fpr-block 0.01 --fpr-step-up 0.2 --seed 42
```

## 1. Qué es el índice

Es la salida `predict_proba` del XGBoost servido para la etiqueta `is_attack_ip`: estima si el acceso procede de una **IP registrada como atacante**, no un ATO confirmado (11 casos en 1 000 000 de accesos no permiten entrenar). La consola lo muestra de 0 a 100.

**No es una probabilidad calibrada.** El entrenamiento pondera la clase positiva con `scale_pos_weight`, así que los puntajes altos exageran la tasa real de ataque (§4). Se lee como un orden: a más índice, más parecido a los accesos atacantes del histórico.

## 2. Condiciones

| Concepto | Valor |
|---|---|
| Test temporal (último 20 % de 1 000 000 de accesos) | 200 000 |
| Mitad de validación (elige umbrales) | 100 000 |
| Mitad de evaluación (mide las bandas) | 100 000 |
| Prevalencia de ataque en test | 11,11 % |
| Tasa de ataque en train | 9,67 % |

Los umbrales se eligen en la primera mitad del test y se miden en la segunda: elegirlos y medirlos sobre los mismos accesos daría una cifra optimista.

## 3. Umbrales de decisión

| Banda | Criterio | Umbral | FPR en validación |
|---|---|---|---|
| Verificar MFA | FPR ≤ 20 % | **0,73** | 20,1 % |
| Bloquear | FPR ≤ 1 % | **0,83** | 1,6 % |

Bloquear se reserva para lo casi seguro y la duda se resuelve con un segundo factor, que es como opera la autenticación basada en riesgo. El objetivo del 1 % es el mismo del indicador `recall@FPR 1 %` de D3; al redondear el umbral a dos decimales (0,83) el FPR medido queda en 1,6 % en validación y en 1,4 % en evaluación.

### Bandas medidas en la mitad de evaluación

**Política vigente (0,73 / 0,83)**

| Banda | Accesos | Precisión (tasa de ataque) | Recall | FPR |
|---|---|---|---|---|
| Permitir | 71,3 % | 2,5 % | 15,5 % | 78,5 % |
| Verificar MFA | 25,4 % | 30,0 % | 66,2 % | 20,1 % |
| Bloquear | 3,3 % | 63,0 % | 18,3 % | 1,4 % |

**Política anterior (0,40 / 0,70)**

| Banda | Accesos | Precisión (tasa de ataque) | Recall | FPR |
|---|---|---|---|---|
| Permitir | 64,4 % | 1,3 % | 7,2 % | 71,8 % |
| Verificar MFA | 6,6 % | 13,0 % | 7,4 % | 6,5 % |
| Bloquear | 29,1 % | 33,8 % | 85,4 % | 21,7 % |

Con la política anterior Bloquear afectaba al 29,1 % de los accesos y al 21,7 % de los legítimos; con la vigente, al 3,3 % y al 1,4 %. La fricción total (verificar + bloquear) queda en un orden parecido, pero se desplaza hacia el segundo factor.

## 4. Calibración por decil (test completo)

| Decil | Puntaje medio | Tasa real de ataque |
|---|---|---|
| 1 | 0,003 | 0,2 % |
| 2 | 0,026 | 1,0 % |
| 3 | 0,046 | 0,6 % |
| 4 | 0,057 | 0,5 % |
| 5 | 0,073 | 0,8 % |
| 6 | 0,139 | 2,1 % |
| 7 | 0,408 | 8,0 % |
| 8 | 0,766 | 26,9 % |
| 9 | 0,818 | 30,7 % |
| 10 | 0,858 | 40,2 % |

## 5. Qué señales mueven el índice

|SHAP| medio sobre una muestra de test; valor base -0,0269 log-odds, es decir, un punto de partida de 49,3 sobre 100 (el ponderado de clases lo sitúa cerca de 50; no es el riesgo medio de la plataforma).

| Señal | \|SHAP\| medio |
|---|---|
| `country_freq` | 1,497 |
| `asn_freq` | 1,043 |
| `login_hour` | 0,133 |
| `login_successful` | 0,070 |
| `rtt_ms` | 0,057 |
| `country_mismatch` | 0,050 |
| `is_new_device` | 0,035 |
| `is_night` | 0,008 |

País y red de la IP concentran casi toda la señal. La codificación por frecuencia convierte cada país y cada ASN en un número propio, así que el modelo aprende la tasa de ataque de cada uno en el histórico: el SHAP de `country_freq` responde a «de qué país viene», no a «qué tan común es».

## 6. Tasa histórica de ataque por país y red (train)

| País | Cuota del tráfico | Tasa de ataque |
|---|---|---|
| NO | 46,6 % | 1,2 % |
| US | 21,9 % | 31,2 % |
| PL | 7,3 % | 11,2 % |
| BR | 4,6 % | 1,6 % |
| IN | 2,4 % | 3,6 % |
| UA | 2,3 % | 1,3 % |
| DE | 2,1 % | 3,2 % |
| GB | 1,9 % | 4,2 % |
| ID | 1,3 % | 14,7 % |
| AU | 1,3 % | 11,4 % |

| ASN | Cuota del tráfico | Tasa de ataque |
|---|---|---|
| AS29695 | 28,3 % | 0,7 % |
| AS393398 | 17,5 % | 32,5 % |
| AS41164 | 5,0 % | 0,6 % |
| AS29492 | 3,1 % | 0,7 % |
| AS205727 | 3,0 % | 6,2 % |
| AS15659 | 2,8 % | 0,7 % |
| AS11427 | 1,2 % | 2,4 % |
| AS398986 | 1,1 % | 68,7 % |
| AS54903 | 1,0 % | 27,4 % |
| AS60117 | 1,0 % | 12,3 % |

**¿La tasa de la categoría explica el signo del aporte?** Sobre la muestra SHAP, entre los aportes de país y red de al menos 0,05:

| Señal | Aportes revisados | Signo coherente con «tasa > media» |
|---|---|---|
| `country_freq` | 19 747 | 95,2 % |
| `asn_freq` | 18 747 | 97,6 % |

El resto refleja interacciones (el país pesa distinto según la red o la hora) y el agrupamiento que impone la codificación por frecuencia: las categorías raras con un volumen parecido comparten valor y el modelo las juzga en bloque. La consola lo advierte cuando ocurre.

Se guardan 87 países y 579 redes con al menos 50 accesos en `backend/app/data/risk_index.json`; la API los adjunta a cada explicación para decir, por ejemplo, qué fracción del tráfico de ese país vino de IPs atacantes. El RBA es sintetizado: los países se reasignaron al azar conservando las proporciones, así que describen la geografía de ataques de la plataforma de origen, no la del país real.

## 7. Condición de servicio: el éxito del acceso viaja fijo

`POST /score` evalúa el acceso antes de saber si tuvo éxito y envía `login_successful = 1`. Forzándolo así en todo el test:

| | AUPRC | AUC-ROC |
|---|---|---|
| Con el valor observado | 0,4511 | 0,8727 |
| Con `login_successful = 1` | 0,4480 | 0,8682 |

La diferencia es pequeña: es una limitación declarada, no un sesgo que cambie el orden.
