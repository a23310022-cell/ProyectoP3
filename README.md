# Actividad integradora – Tercer Parcial (7B)
**Alumno:** José Andrés Luna Méndez · **Registro:** 23310022 · **Grupo:** 7B
## Análisis de datos aplicado al proyecto: Detección de QR dinámicos (offline/online) con Python + React y encriptación Fernet + Ed25519

**Pregunta de análisis:** ¿Qué tipo de incidencias concentran los fallos de validación de los QR dinámicos, podemos clasificar automáticamente lo que captura la cámara del escáner, y cuándo habrá picos de validaciones para escalar el servidor de verificación y preparar el modo offline?

### Estructura
```
23310022.7B.3P.Proyecto/
├── 23310022.7B.3P.Proyecto.pdf        Reporte técnico
├── notebook/Actividad_3P_QR_Dinamicos.ipynb   Notebook ejecutado (fases 5.1 → 7.5)
├── src/generar_datos_raw.py           Genera la zona raw (semilla 7, reproducible)
├── datalake/
│   ├── raw/        (bronce) audio .wav · imagenes .png · texto .txt · series .csv
│   ├── processed/  (plata)  matrices de características en Parquet
│   ├── curated/    (oro)    temas NMF, modelo LDA, pronóstico SARIMA, tablas
│   ├── catalogo_datos.csv
│   └── catalogo_datos.json
├── docs/diagrama_integracion_datalake.png
├── docs/figuras/                      Todas las gráficas del reporte
└── requirements.txt
```

### Cómo reproducir
```bash
pip install -r requirements.txt
cd notebook
jupyter nbconvert --to notebook --execute Actividad_3P_QR_Dinamicos.ipynb   # o abrir en Jupyter y "Run All"
```
Si `datalake/raw` está vacío, el notebook ejecuta `src/generar_datos_raw.py`
(para el audio se necesita la carpeta `recordings` del Free Spoken Digit Dataset:
https://github.com/Jakobovski/free-spoken-digit-dataset).

### Resultados principales
| Fase | Resultado |
|---|---|
| 5 | 120 clips → 32 rasgos (MFCC, RMS, ZCR, centroide); 300 logs → TF-IDF 325 términos; 200 capturas → HOG 1764 |
| 6 PCA | 11/32 comp. explican 90 % en audio, 119/1764 en HOG |
| 6.1 NMF | 5 temas de incidencias, pureza 97 % |
| 6.2 ICA | recupera 2 voces + ruido con r ≈ 1.00 (PCA r ≈ 0.90) |
| 6.3 LDA | audio 0.98 con 3 dim. (PCA 2D 0.39); imágenes PCA(20)+LDA 0.93 |
| 7 | SARIMA(1,1,1)(0,1,1,7): MAPE 4 %, residuos ruido blanco; escalar a 4 workers en días hábiles |
