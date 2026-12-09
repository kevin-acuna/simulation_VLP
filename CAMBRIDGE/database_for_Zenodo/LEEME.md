# Base de datos del paper TIM para Zenodo

Todo lo que se sube a Zenodo está en `upload/` (16 archivos, 10.8 GB), listo tal cual. El resto de la carpeta sirve
para regenerarlo y verificarlo.

| Elemento | Qué es |
|---|---|
| `upload/` | **Los archivos que se suben a Zenodo** (generados, ignorados por git: no hacer commit) |
| `zenodo_form.md` | Valores para copiar en el formulario de Zenodo |
| `build_package.py` | Genera `upload/` a partir de las sesiones originales (solo las lee) |
| `check_package.py` | Verifica `upload/` antes de subir |
| `verify_against_paper.m` | Comprueba que las tablas publicadas reproducen los resultados de D2 y D3 del paper |
| `static/` | Fuentes de los archivos de texto que se suben (README del dataset, licencia, ejemplos); se editan aquí, no en `upload/` |

## Contenido

- **D1** escaneo de calibración (19 881 registros, PD plano), **D2** malla (125 posiciones x K = 10) y **D3**
  prueba ciega (131 posiciones x K = 5, con las estimaciones en vivo): los tres datasets del paper.
- Para D1, D2 y D3, una tabla lista para usar (`*_RSS.csv`: X, Y, Z en m, ángulo, normal del PD, RSS) y las
  sesiones originales en ZIP (points.csv, estimates.csv en D3, session.json y las formas de onda crudas `.npz`).
- `README.md` en inglés: geometría, columnas, formato de las ondas, cómo citar. Ejemplos en Python y MATLAB.

## Verificado (23/11/2026; metadatos actualizados al manuscrito v2.0 el 09/12/2026)

- `python check_package.py`: 0 fallos (archivos y límites de Zenodo, MD5, CRC de los ZIP, conteos, cada onda
  referenciada presente, sin rutas locales, tablas = points.csv, RSS recalculado desde las ondas, columnas
  documentadas).
- `matlab -batch "verify_against_paper"`: las tablas publicadas dan 3.656514 cm (D2) y 4.100633 cm (D3), idénticos
  al pipeline del paper.
- Ejemplos de Python y MATLAB probados sobre una extracción de `D2_grid.zip`.

## Para el GO del profesor

Autores, afiliaciones, contacto y financiación ya están tomados del manuscrito v2.0 (09/12/2026), y el título es el de
`AcunaDataset2026` en references.bib. Queda por confirmar:

1. **Permiso** del LiFi R&D Centre (Cambridge), donde se adquirieron los datos, para publicarlos en abierto.
2. **ORCID** de cada autor (para el formulario).
3. **Licencia**: propuesta CC BY 4.0.
4. **Momento de publicación** (ver "Citas y DOI").

## Citas y DOI

- **DOI reservado: 10.5281/zenodo.25025255** (09/12/2026). Ya está en el README del dataset (`DOI` de
  `build_package.py`) y en `AcunaDataset2026` de references.bib (`doi` y `url`). No funciona como enlace hasta que se
  publique el registro. No borrar el borrador: el DOI reservado se perdería. Si se publica en 2027, cambiar `year`
  en references.bib y volver a ejecutar `build_package.py` (el año de la cita del README es el del día del build).
- Ese DOI es el de la versión 1.0. Al publicar, Zenodo crea además un "concept DOI" que apunta siempre a la última
  versión. Para el paper conviene el de la versión 1.0, que identifica exactamente los datos usados.
- **Revisores**: si el registro sigue en borrador cuando se envía el paper, el DOI aún no funciona. Hay dos
  opciones: publicarlo al enviar el paper (abierto), o publicarlo con los archivos restringidos o en embargo y dar a
  los revisores un enlace de acceso (Share, Links, "Can view").
- **Después de publicar**: los metadatos se pueden editar siempre, sin cambiar el DOI. Cuando el paper tenga DOI, se
  añade en Related works como "Is supplement to" y Zenodo enlaza los dos registros. El README subido no se puede
  cambiar después de 30 días; por eso dice "submitted to IEEE TIM" y remite a la página de Zenodo para la
  referencia publicada.

## Pasos después del GO

1. Hecho: borrador creado y DOI reservado (10.5281/zenodo.25025255), integrado en el README y en references.bib.
2. Hecho: `python check_package.py` termina con 0 fallos y 0 placeholders.
3. Subir los 16 archivos de `upload/` (arrastrarlos al recuadro). Los cuatro ZIP de D1 pesan entre 2.1 y 2.7 GB:
   mejor con cable, de a uno o dos. Comprobar que los MD5 que muestra Zenodo coinciden con `upload/checksums.md5`.
4. Rellenar el formulario con `zenodo_form.md` y marcar `README.md` como vista previa por defecto (columna Preview).
5. **Save draft** y **Preview**. Para que el profesor lo revise antes de publicar: **Share**, pestaña Links,
   permiso "Can preview draft", y enviarle el enlace.
6. **Publish**. Los archivos solo se pueden modificar durante 30 días (luego, nueva versión).
7. Cuando el paper tenga DOI: añadirlo en Related works ("Is supplement to").

## Decisiones de preparación

- D3 = las 131 posiciones del paper: puntos 1-47 de la primera sesión y las 84 posiciones completas de la segunda.
  En el session.json de D3 se quitaron el resumen en vivo y la hora de fin (se referían a la sesión entera) y los
  conteos corresponden a lo publicado.
- Solo se suben los archivos necesarios para usar los datos. No se suben los registros del software de
  adquisición: espectros reducidos `fft/*.csv` (se recalculan desde las ondas), `plan.csv` (ruta planificada),
  `trajectory.csv` (telemetría a 10 Hz) ni el README.txt automático de cada sesión. Se quitó la columna `fft_file`
  de points.csv, las columnas constantes `pass` y `n_acq`, los picos FFT `<f>kHz_fft_Vrms` (el RSS del paper es la
  proyección `<f>kHz_wave_Vrms`), los tonos de 300/700/900 kHz en D3 y las columnas de inclinación (todas 0) del
  estimates.csv de la segunda sesión de D3. El README dice "after the receiver has settled" (sin cifra).
- session.json conserva solo la configuración de la adquisición. Se quitaron rutas locales, IP, números de serie,
  la copia de la configuración interna del software, los ajustes de pantalla del osciloscopio (FFT, base de tiempo
  al conectar), los WaveGen del osciloscopio, la semilla y la región de muestreo del demostrador, el tiempo de espera
  (`settle_s`), las reanudaciones de D1 y el historial de renombrado y de conversión de z (las z ya están en mm reales). Lista exacta: `DROP_*` en `build_package.py`.
- Normales de las tablas `*_RSS.csv`: α0 = 66.5° (calibrado en el paper) y la inclinación del adaptador
  (`pd_tilt_deg`).
- El README no menciona el subconjunto de D1 usado para la calibración.
- No se publican los registros repetidos (sesiones de ruido del 13/10, antes "R"), por decisión del autor.
- Rango de D3: X, Y ∈ [0, 1.4] m, como en el paper. En lo publicado no aparece otro rango: las carpetas de sesión se
  llaman `session_<fecha-hora>` y el session.json de D3 no incluye la región de muestreo del demostrador
  (`region_x/y/z`). El rango de D2 (malla de 0.1 a 1.3 m) es el de la malla real, igual que en el paper.
- Título del dataset (Zenodo y `AcunaDataset2026` de references.bib, que comparten main.tex y main_clean.tex):
  "3-D Visible Light Positioning With a Single LED and a Single Reorientable Photodiode: Measurement Datasets".
- Si cambia la selección de datos: `python build_package.py --force` (rehace los ZIP, 1-2 min) y volver a verificar.
