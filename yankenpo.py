#!/usr/bin/env python3
"""Yan ken po (piedra, papel o tijera) contra la computadora, usando la cámara.

Correr en Windows:  .venv\\Scripts\\python yankenpo.py
Correr en Linux:    .venv/bin/python yankenpo.py
Salir:              tecla q o Esc sobre la ventana de video.

Pasos: imagen de la cámara -> MediaPipe ubica 21 puntos en la mano
       -> se reconoce la jugada según qué dedos están levantados
       -> la computadora elige la suya al azar, se comparan
       -> se dice quién ganó y se anota en el marcador.
"""

import argparse
import math
import random
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

# Modelo de MediaPipe que ubica los puntos de la mano.
MODEL_PATH = Path(__file__).parent / "models" / "hand_landmarker.task"

LANGUAGE = "es"  # idioma de la voz
MOVES = ["piedra", "papel", "tijera"]
# Cada jugada le gana a la que tiene al lado: piedra rompe tijera, etc.
BEATS = {"piedra": "tijera", "tijera": "papel", "papel": "piedra"}

# Tiempos de una ronda, en segundos desde que empieza la cuenta.
BEAT = 0.8             # cada palabra (yan, ken, po) dura esto
READ_START = 2.4       # desde aquí se mira la mano del jugador
READ_END = 3.0         # aquí se decide la jugada
RESULT_SECONDS = 3.5   # cuánto se muestra el resultado
FIST_SECONDS = 0.5     # cuánto hay que mantener el puño para empezar

# Números de los puntos de la mano según MediaPipe (0 a 20).
WRIST = 0  # muñeca
# (punta, nudillo del medio) de índice, medio, anular y meñique.
FINGERS = [(8, 6), (12, 10), (16, 14), (20, 18)]

# Pares de puntos que se unen con una línea para dibujar la mano.
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]


def _dist(a, b):
    """Distancia entre dos puntos de la mano."""
    return math.dist((a.x, a.y, a.z), (b.x, b.y, b.z))


def fingers_up(lm):
    """Dice, para índice, medio, anular y meñique, si cada uno está levantado.

    Un dedo está levantado cuando su punta queda más lejos de la muñeca que
    su nudillo del medio. Al doblarlo, la punta vuelve hacia la palma.
    """
    return [_dist(lm[tip], lm[WRIST]) > _dist(lm[pip], lm[WRIST]) for tip, pip in FINGERS]


def read_move(lm):
    """Devuelve "piedra", "papel", "tijera" o None si la mano no es ninguna.

    El pulgar no se toma en cuenta: así la regla es más simple y falla menos.
    """
    index, middle, ring, pinky = fingers_up(lm)
    if not (index or middle or ring or pinky):
        return "piedra"            # ningún dedo levantado: puño
    if index and middle and ring and pinky:
        return "papel"             # los cuatro levantados: mano abierta
    if index and middle and not ring and not pinky:
        return "tijera"            # solo índice y medio
    return None


def winner(player, computer):
    """Devuelve "jugador", "computadora" o "empate"."""
    if player == computer:
        return "empate"
    return "jugador" if BEATS[player] == computer else "computadora"


class Game:
    """Lleva la ronda: espera el puño, cuenta yan-ken-po, lee la mano y decide.

    Estados: "espera", "cuenta", "resultado".
    """

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.state = "espera"
        self.score = {"jugador": 0, "computadora": 0, "empate": 0}
        self.fist_since = None
        self.start = 0.0
        self.samples = []
        self.computer = None
        self.player = None
        self.outcome = None
        self.result_at = 0.0

    def word(self, now):
        """La palabra de la cuenta que toca mostrar: YAN, KEN o PO."""
        beat = int((now - self.start) / BEAT)
        return ["YAN", "KEN", "PO!"][min(beat, 2)]

    def update(self, move, now):
        """Recibe la jugada que se ve ahora (o None) y devuelve qué decir, si algo."""
        if self.state == "espera":
            # La ronda empieza cuando el jugador mantiene el puño un momento.
            if move != "piedra":
                self.fist_since = None
                return None
            if self.fist_since is None:
                self.fist_since = now
            if now - self.fist_since < FIST_SECONDS:
                return None
            # La computadora elige AHORA, antes de ver la jugada: no hace trampa.
            self.computer = self.rng.choice(MOVES)
            self.state, self.start, self.samples = "cuenta", now, []
            return "yan ken po"

        if self.state == "cuenta":
            elapsed = now - self.start
            if elapsed >= READ_START and move is not None:
                self.samples.append(move)
            if elapsed < READ_END:
                return None
            self.state, self.result_at, self.fist_since = "resultado", now, None
            if not self.samples:
                self.player, self.outcome = None, None
                return "no vi tu jugada"
            # La jugada del jugador es la que más se vio en ese ratito.
            self.player = Counter(self.samples).most_common(1)[0][0]
            self.outcome = winner(self.player, self.computer)
            self.score[self.outcome] += 1
            ending = {"jugador": "ganaste", "computadora": "gané yo", "empate": "empate"}[self.outcome]
            return f"saqué {self.computer}, {ending}"

        # Estado "resultado": se muestra un rato y se vuelve a esperar.
        if now - self.result_at >= RESULT_SECONDS:
            self.state = "espera"
        return None


# Windows: usa la voz que ya trae el sistema, eligiendo una en español si existe.
_POWERSHELL_SPEAK = (
    "Add-Type -AssemblyName System.Speech; "
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    "$v = $s.GetInstalledVoices() | Where-Object "
    "{{ $_.Enabled -and $_.VoiceInfo.Culture.Name -like '{lang}*' }} "
    "| Select-Object -First 1; "
    "if ($v) {{ $s.SelectVoice($v.VoiceInfo.Name) }}; "
    "$s.Speak('{word}')"
)


class Speaker:
    """Dice frases con la voz del sistema, sin detener el video."""

    def __init__(self, language=LANGUAGE, enabled=True):
        self.language = language
        self.program = None
        if not enabled:
            return
        if sys.platform == "win32":
            name = "powershell"
        elif sys.platform == "darwin":
            name = "say"
        else:
            name = "spd-say"
        self.program = shutil.which(name)
        if not self.program:
            print(f"No se encontró '{name}': el juego se mostrará sin voz.")

    def _command(self, text):
        if sys.platform == "win32":
            # Un apóstrofo dentro del texto cortaría el comando: se duplica.
            safe = text.replace("'", "''")
            script = _POWERSHELL_SPEAK.format(lang=self.language, word=safe)
            return [self.program, "-NoProfile", "-Command", script]
        if sys.platform == "darwin":
            return [self.program, text]
        return [self.program, "-l", self.language, text]

    def say(self, text):
        print(f"-> {text}", flush=True)
        if self.program:
            subprocess.Popen(
                self._command(text),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                # En Windows evita que parpadee una ventana negra.
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )


# Brillo medio (0 a 255) por debajo del cual la imagen se considera negra.
DARK_LEVEL = 8

DARK_HELP = """
La imagen de la cámara sale negra. Revisa, en este orden:
  1. Que ningún otro programa esté usando la cámara. Cierra los otros
     experimentos, Zoom, Meet, Teams y la app Cámara de Windows.
  2. La tapa o el interruptor de privacidad de la cámara.
  3. Si tu computadora tiene dos cámaras, prueba la otra agregando
     --camera 1 al comando (por ejemplo: correr --camera 1).
"""


def _gives_image(cap):
    """Lee unas pocas imágenes y dice si alguna no es negra.

    Las primeras imágenes de una cámara suelen salir oscuras mientras
    ajusta la luz, por eso se le da hasta un segundo.
    """
    for _ in range(25):
        ok, frame = cap.read()
        if ok and frame.mean() > DARK_LEVEL:
            return True
    return False


def open_camera(index, method="auto"):
    """Abre la cámara probando los métodos de cada sistema.

    En Windows hay dos métodos (DirectShow y Media Foundation). Con
    algunas cámaras uno de los dos entrega una imagen negra, así que se
    prueba el primero y, si sale negro o no abre, se pasa al segundo.
    Solo un programa puede usar la cámara a la vez.
    """
    if sys.platform == "win32":
        backends = {"dshow": [cv2.CAP_DSHOW], "msmf": [cv2.CAP_MSMF]}.get(
            method, [cv2.CAP_DSHOW, cv2.CAP_MSMF])
    elif sys.platform.startswith("linux"):
        backends = [cv2.CAP_V4L2, cv2.CAP_ANY]
    else:
        backends = [cv2.CAP_ANY]

    opened_dark = None
    for backend in backends:
        cap = cv2.VideoCapture(index, backend)
        if not cap.isOpened():
            cap.release()
            continue
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)  # por si otra app dejó el foco fijo
        if _gives_image(cap):
            return cap
        # Abrió pero se ve negro: se suelta para poder probar el otro método.
        cap.release()
        if opened_dark is None:
            opened_dark = backend

    if opened_dark is None:
        return cv2.VideoCapture()  # ningún método abrió la cámara
    # Todos se ven negros. Puede ser un cuarto oscuro: se sigue, con aviso.
    print(DARK_HELP, flush=True)
    cap = cv2.VideoCapture(index, opened_dark)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap


def _text(frame, text, y, scale, color, thick=2):
    """Escribe un texto centrado, con borde negro para que se lea sobre el video."""
    (w, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)
    x = (frame.shape[1] - w) // 2
    cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thick + 4)
    cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick)


# Los textos en pantalla van sin tildes porque OpenCV no las dibuja.
OUTCOME_TEXT = {
    "jugador": ("GANASTE", (0, 220, 0)),
    "computadora": ("GANA LA PC", (0, 0, 255)),
    "empate": ("EMPATE", (0, 200, 255)),
}


def draw(frame, lm, move, game, now):
    h, w = frame.shape[:2]
    if lm is not None:
        pts = [(int(p.x * w), int(p.y * h)) for p in lm]
        for a, b in HAND_CONNECTIONS:
            cv2.line(frame, pts[a], pts[b], (0, 200, 0), 2)
        for p in pts:
            cv2.circle(frame, p, 4, (0, 0, 255), -1)

    if game.state == "espera":
        _text(frame, "Cierra la mano para empezar", 50, 0.9, (255, 255, 255))
    elif game.state == "cuenta":
        _text(frame, game.word(now), 110, 3.0, (0, 255, 255), 6)
    elif game.outcome is None:
        _text(frame, "No vi tu jugada", 60, 1.1, (0, 200, 255), 3)
    else:
        text, color = OUTCOME_TEXT[game.outcome]
        _text(frame, text, 70, 1.8, color, 4)
        _text(frame, f"Tu: {game.player.upper()}   PC: {game.computer.upper()}", 120, 0.9, (255, 255, 255))

    seen = move if move else "-"
    cv2.putText(frame, f"Veo: {seen}", (12, h - 44), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    s = game.score
    cv2.putText(frame, f"Tu {s['jugador']}   PC {s['computadora']}   Empates {s['empate']}",
                (12, h - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--camera", type=int, default=0,
                    help="número de cámara (0 es la principal)")
    ap.add_argument("--metodo", choices=["auto", "dshow", "msmf"], default="auto",
                    help="método de captura en Windows; probar_camara.bat dice cuál conviene")
    ap.add_argument("--no-window", action="store_true",
                    help="correr sin la ventana de video")
    ap.add_argument("--mute", action="store_true",
                    help="jugar sin voz")
    ap.add_argument("--seconds", type=float, default=0,
                    help="detenerse solo después de estos segundos (0 = no detenerse)")
    args = ap.parse_args()

    if not MODEL_PATH.exists():
        raise SystemExit(f"Falta el archivo del modelo: {MODEL_PATH}")

    cap = open_camera(args.camera, args.metodo)
    if not cap.isOpened():
        raise SystemExit(
            f"No se pudo abrir la cámara {args.camera}. Solo un programa puede usarla a la vez: "
            "cierra los otros experimentos, Zoom, Meet o Teams y vuelve a intentar."
        )

    options = vision.HandLandmarkerOptions(
        # El modelo se lee aquí y se entrega ya cargado. Si se diera solo la
        # ruta, en Windows falla cuando la carpeta tiene tildes o ñ.
        base_options=BaseOptions(model_asset_buffer=MODEL_PATH.read_bytes()),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
    )
    speaker = Speaker(enabled=not args.mute)
    game = Game()
    start = time.monotonic()
    frames = 0
    stamp = -1

    with vision.HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("La cámara dejó de enviar imágenes.")
                break
            frames += 1
            now = time.monotonic()

            frame = cv2.flip(frame, 1)  # como un espejo, se siente más natural
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            # MediaPipe exige que cada imagen tenga un tiempo mayor que la
            # anterior. En Windows el reloj avanza a saltos y dos imágenes
            # seguidas pueden marcar lo mismo, así que se suma al menos 1.
            stamp = max(stamp + 1, int((now - start) * 1000))
            result = landmarker.detect_for_video(image, stamp)

            lm, move = None, None
            if result.hand_landmarks:
                lm = result.hand_landmarks[0]
                # Los puntos "world" están en metros, así que las distancias
                # no se deforman por la forma de la imagen.
                move = read_move(result.hand_world_landmarks[0])

            phrase = game.update(move, now)
            if phrase:
                speaker.say(phrase)

            if not args.no_window:
                if frame.mean() <= DARK_LEVEL:
                    # Sin tildes: OpenCV no las dibuja.
                    cv2.putText(frame, "Imagen negra: otra app usa la camara?", (12, frame.shape[0] // 2),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                draw(frame, lm, move, game, now)
                cv2.imshow("Yan ken po (q para salir)", frame)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
            if args.seconds and now - start >= args.seconds:
                break

    elapsed = time.monotonic() - start
    cap.release()
    cv2.destroyAllWindows()
    s = game.score
    print(f"{frames} imágenes en {elapsed:.1f} s ({frames / max(elapsed, 1e-6):.1f} por segundo). "
          f"Marcador: tú {s['jugador']}, computadora {s['computadora']}, empates {s['empate']}")


if __name__ == "__main__":
    main()
