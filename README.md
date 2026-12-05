# Yan ken po contra la computadora

Piedra, papel o tijera contra la computadora, usando solo la cámara. Muestras el puño, la computadora cuenta «yan, ken, po», sacas tu jugada y te dice quién ganó.

- Clase paso a paso: https://ollerenac-uni.github.io/yan-ken-po/
- Diapositivas: https://ollerenac-uni.github.io/yan-ken-po/slides/
- Guía de laboratorios: https://ollerenac-uni.github.io/yan-ken-po/guia.html ([PDF](https://ollerenac-uni.github.io/yan-ken-po/guia-laboratorios.pdf))

## Atajo en Windows

Si ya preparaste tu computadora con el [preparador](https://ollerenac-uni.github.io/vision-por-computadora/) (se hace una sola vez y sirve para todos los experimentos), descarga el [ZIP del proyecto](https://github.com/ollerenac-uni/yan-ken-po/archive/refs/heads/main.zip), extráelo y haz doble clic en `correr.bat`.

## Instalación paso a paso en Windows

Necesitas Windows 10 u 11, cámara web y parlantes.

1. Instala [Python 3.12](https://www.python.org/downloads/windows/). En el instalador, marca **Add python.exe to PATH**.
2. Descarga el [ZIP del proyecto](https://github.com/ollerenac-uni/yan-ken-po/archive/refs/heads/main.zip) y extráelo.
3. Entra a la carpeta extraída, escribe `cmd` en la barra de dirección y presiona Enter.
4. Copia y pega estos tres comandos, uno por uno:

```bat
python -m venv .venv
```

```bat
.venv\Scripts\python -m pip install -r requirements.txt
```

```bat
.venv\Scripts\python yankenpo.py
```

El segundo comando descarga las herramientas y puede tardar unos minutos. El tercero abre la ventana con la cámara. Las siguientes veces solo hace falta el tercer comando.

## Cómo se juega

1. Muestra el **puño** y mantenlo medio segundo: empieza la cuenta.
2. La pantalla muestra **YAN**, **KEN** y **PO**. En PO saca tu jugada y mantenla un momento.
3. La computadora dice qué sacó y quién ganó, y suma al marcador.
4. Para otra ronda, vuelve a mostrar el puño. Para salir, presiona `q` sobre la ventana.

| Jugada | Cómo se hace |
|---|---|
| Piedra | Mano cerrada: ningún dedo levantado. |
| Papel | Mano abierta: los cuatro dedos levantados. |
| Tijera | Solo índice y medio levantados. |

El pulgar no se toma en cuenta. La computadora elige su jugada al azar antes de ver tu mano.

## Instalación rápida en Linux

Necesitas Python 3.10 o superior, `git` y, para la voz, `speech-dispatcher` (el comando `spd-say`).

```bash
git clone https://github.com/ollerenac-uni/yan-ken-po.git
cd yan-ken-po
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python yankenpo.py
```

## Opciones

Se agregan al final del comando que corre la aplicación.

| Opción | Qué hace |
|---|---|
| `--camera 1` | Usa otra cámara, si hay más de una. |
| `--mute` | Juega sin voz. |

## Si algo no funciona

| Lo que ves | Qué hacer |
|---|---|
| `python` no se reconoce como comando | Faltó marcar **Add python.exe to PATH**. Abre de nuevo el instalador de Python, elige *Modify* y márcalo. Cierra la terminal y ábrela otra vez. |
| No se pudo abrir la cámara | Cierra Zoom, Meet o Teams. Si tienes dos cámaras, prueba con `--camera 1`. |
| No empieza la cuenta | Abajo a la izquierda debe decir "Veo: piedra" durante medio segundo. Cierra bien la mano y acércala. |
| Dice "No vi tu jugada" | Mantén la jugada quieta dentro de la imagen un momento después de PO. |
| Se ve el resultado pero no se escucha | Revisa el volumen y el parlante seleccionado. |
| En Windows la voz llega tarde | Puede demorar cerca de un segundo; guíate por las palabras de la pantalla. |
| Error con "DLL load failed" | Instala *Microsoft Visual C++ Redistributable* y vuelve a intentar. |

## Qué hay en el repositorio

| Archivo | Para qué sirve |
|---|---|
| `yankenpo.py` | El juego. |
| `correr.bat` | Abre el experimento con doble clic en Windows. |
| `probar_camara.bat` | Prueba las cámaras y dice cuál usar si la imagen sale negra o borrosa. |
| `requirements.txt` | Las herramientas que se instalan (MediaPipe y, con ella, OpenCV). |
| `models/hand_landmarker.task` | El modelo de Google que ubica los 21 puntos de la mano. |
| `index.html` | La página de la clase. |
| `slides/` | Las diapositivas. |

## Estado de las pruebas

El juego fue probado en Ubuntu 22.04 con Python 3.10. La instalación en Windows sigue los paquetes publicados para Windows, pero todavía no fue probada en una computadora con Windows.
