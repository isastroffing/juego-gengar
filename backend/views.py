import os
import random
import json
import cv2
import numpy as np
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from backend.models import Personaje, PersonajeSeleccionado
from backend.generar_imagen.Jugador import Jugador

W = 1000
HUD_H = 48
LAB_H = 500
H = HUD_H + LAB_H
PATH = os.getcwd()

# --- 1. FUNCIÓN PARA GENERAR EL LABERINTO ALEATORIO (Matriz) ---
def crear_matriz_laberinto(ancho_celdas, alto_celdas):
    w = ancho_celdas if ancho_celdas % 2 != 0 else ancho_celdas + 1
    h = alto_celdas if alto_celdas % 2 != 0 else alto_celdas + 1
    
    grid = [[1 for _ in range(w)] for _ in range(h)]
    
    def obtener_vecinos(x, y):
        vecinos = []
        direcciones = [(0, -2), (0, 2), (-2, 0), (2, 0)]
        for dx, dy in direcciones:
            nx, ny = x + dx, y + dy
            if 0 < nx < w - 1 and 0 < ny < h - 1:
                if grid[ny][nx] == 1:
                    vecinos.append((nx, ny, dx // 2, dy // 2))
        return vecinos

    stack = [(1, 1)]
    grid[1][1] = 0

    while stack:
        x, y = stack[-1]
        vecinos = obtener_vecinos(x, y)
        if vecinos:
            nx, ny, pdx, pdy = random.choice(vecinos)
            grid[y + pdy][x + pdx] = 0
            grid[ny][nx] = 0
            stack.append((nx, ny))
        else:
            stack.pop()
            
    return grid

# --- 2. FUNCIÓN PARA DIBUJAR LAS LÍNEAS DEL LABERINTO EN OPENCV ---
def dibujar_laberinto_en_imagen(img, grid):
    filas = len(grid)
    cols = len(grid[0])
    
    cell_w = W / cols
    cell_h = LAB_H / filas
    pad = 5  
    
    color_pared = (28, 28, 28)
    color_relieve = (75, 75, 105)
    
    for y in range(filas):
        for x in range(cols):
            if grid[y][x] == 1:
                izq = pad if (x == 0 or grid[y][x - 1] == 0) else 0
                der = pad if (x == cols - 1 or grid[y][x + 1] == 0) else 0
                arr = pad if (y == 0 or grid[y - 1][x] == 0) else 0
                aba = pad if (y == filas - 1 or grid[y + 1][x] == 0) else 0

                x1 = int(x * cell_w) + izq
                y1 = int(y * cell_h) + HUD_H + arr
                x2 = int((x + 1) * cell_w) - der
                y2 = int((y + 1) * cell_h) + HUD_H - aba
                
                cv2.rectangle(img, (x1, y1), (x2, y2), color_pared, -1)
                if arr > 0:
                    cv2.line(img, (x1, y1), (x2, y1), color_relieve, 2)
                if izq > 0:
                    cv2.line(img, (x1, y1), (x1, y2), color_relieve, 2)

# --- ENDPOINT 1: Selección de personaje (Vista HTML) ---
def seleccion_personaje(request):
    personajes_db = Personaje.objects.all()
    personajes = []
    
    for p in personajes_db:
        foo = {
            "id": p.id,
            "nombre": p.nombre,
            "imagen_url": p.imagen.url
        }
        personajes.append(foo)
        
    ps = PersonajeSeleccionado.objects.first()
    personaje_seleccionado = None
    if ps and ps.seleccionado:
        personaje_seleccionado = {
            "nombre": ps.seleccionado.nombre,
            "imagen_url": ps.seleccionado.imagen.url
        }
    
    return render(request, "seleccion_personaje.html", {
        "personajes": personajes, 
        "personaje_seleccionado": personaje_seleccionado
    })
# --- ENDPOINT GET: personajes en JSON ---
def listar_personajes_api(request):
    if request.method == "GET":
        personajes_db = Personaje.objects.all()
        lista = []
        for p in personajes_db:
            lista.append({
                "id": p.id,
                "nombre": p.nombre,
                "velocidad": p.velocidad,
                "imagen_url": p.imagen.url if p.imagen else ""
            })
        return JsonResponse({"personajes": lista}, status=200)
    return JsonResponse({"error": "Método no permitido"}, status=405)

# --- ENDPOINT 2: Guardar personaje seleccionado (POST) ---
@require_POST
def seleccionar_personaje(request, id):
    personaje = get_object_or_404(Personaje, id=id)
    ps = PersonajeSeleccionado.objects.first()
    if ps:
        ps.seleccionado = personaje
        ps.save()
    else:
        PersonajeSeleccionado.objects.create(seleccionado=personaje)
    return JsonResponse({"id": personaje.id, "nombre": personaje.nombre})

def dibujar_corazon(img, cx, cy, tamano, color):
    r = int(tamano * 0.35)
    cv2.circle(img, (cx - r, cy - int(r * 0.3)), r, color, -1)
    cv2.circle(img, (cx + r, cy - int(r * 0.3)), r, color, -1)
    puntos = np.array([
        [cx - 2 * r, cy - int(r * 0.1)],
        [cx + 2 * r, cy - int(r * 0.1)],
        [cx, cy + int(tamano * 0.9)]
    ], np.int32)
    cv2.fillPoly(img, [puntos], color)

def dibujar_tesoro(img, tx, ty, tw, th):
    cx, cy = tx + tw // 2, ty + th // 2
    cv2.circle(img, (cx, cy), int(tw * 0.85), (200, 240, 255), -1)
    cv2.circle(img, (cx, cy), int(tw * 0.85), (0, 215, 255), 1)
    cv2.rectangle(img, (tx, ty + int(th * 0.35)), (tx + tw, ty + th), (30, 80, 150), -1)
    cv2.rectangle(img, (tx, ty), (tx + tw, ty + int(th * 0.35)), (50, 110, 190), -1)
    cv2.line(img, (tx, ty + int(th * 0.35)), (tx + tw, ty + int(th * 0.35)), (0, 215, 255), 2)
    cv2.rectangle(img, (tx + int(tw * 0.4), ty + int(th * 0.25)),
                  (tx + int(tw * 0.6), ty + int(th * 0.55)), (0, 215, 255), -1)
    cv2.rectangle(img, (tx, ty), (tx + tw, ty + th), (20, 40, 80), 2)


def toco_tesoro(x, y, w_pers, h_pers, tx, ty, tw, th):
    return (x < tx + tw and x + w_pers > tx and
            y < ty + th and y + h_pers > ty)

def dibujar_pantalla_derrota(pasos_logrados):
    img = np.full((H, W, 3), (22, 16, 42), dtype=np.uint8)

    for i in range(-H, W, 35):
        cv2.line(img, (i, 0), (i + H, H), (32, 22, 58), 1)

    cv2.rectangle(img, (35, 35), (W - 35, H - 35), (45, 45, 220), 4)
    cv2.rectangle(img, (48, 48), (W - 48, H - 48), (80, 70, 255), 1)

    cx, cy = W // 2, 155
    color_hueso = (230, 230, 240)
    color_sombra = (160, 160, 180)
    color_ojo = (22, 16, 42)

    cv2.circle(img, (cx, cy), 46, color_hueso, -1)
    cv2.rectangle(img, (cx - 26, cy + 25), (cx + 26, cy + 58), color_hueso, -1)
    cv2.circle(img, (cx, cy), 46, color_sombra, 2)

    cv2.circle(img, (cx - 17, cy + 4), 12, color_ojo, -1)
    cv2.circle(img, (cx + 17, cy + 4), 12, color_ojo, -1)
    nariz = np.array([[cx, cy + 16], [cx - 6, cy + 28], [cx + 6, cy + 28]], np.int32)
    cv2.fillPoly(img, [nariz], color_ojo)

    for dx in [-14, -5, 5, 14]:
        cv2.line(img, (cx + dx, cy + 40), (cx + dx, cy + 56), color_ojo, 2)

    cv2.line(img, (cx - 65, cy + 45), (cx + 65, cy + 75), color_hueso, 6)
    cv2.line(img, (cx + 65, cy + 45), (cx - 65, cy + 75), color_hueso, 6)

    for i in range(3):
        dibujar_corazon(img, (W // 2 - 45) + i * 45, 255, 16, (65, 55, 95))

    def centrar_texto(texto, y_pos, escala, color, grosor):
        (tw_txt, _), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, escala, grosor)
        x_pos = (W - tw_txt) // 2
        cv2.putText(img, texto, (x_pos + 3, y_pos + 3), cv2.FONT_HERSHEY_SIMPLEX, escala, (10, 5, 20), grosor + 1)
        cv2.putText(img, texto, (x_pos, y_pos), cv2.FONT_HERSHEY_SIMPLEX, escala, color, grosor)

    centrar_texto("GAME OVER - PEPEPERDEDORRR", 335, 1.35, (70, 70, 255), 3)
    centrar_texto(f"te quedaste sin vidas tras dar {pasos_logrados} pasos", 390, 0.85, (235, 235, 245), 2)

    cv2.rectangle(img, (210, 430), (W - 210, 478), (45, 30, 85), -1)
    cv2.rectangle(img, (210, 430), (W - 210, 478), (110, 90, 255), 1)
    centrar_texto("presiona W, A, S, D o reinicia para intentarlo de nuevo", 460, 0.65, (180, 210, 255), 2)

    return img

def dibujar_pantalla_victoria(pasos_logrados, vidas_restantes):
    img = np.full((H, W, 3), (24, 42, 18), dtype=np.uint8)

    for i in range(-H, W, 35):
        cv2.line(img, (i, 0), (i + H, H), (34, 58, 26), 1)

    rng = random.Random(42)
    colores_confeti = [
        (0, 215, 255),   # dorado
        (80, 255, 120),  # verde neón
        (255, 180, 80),  # celeste
        (180, 100, 255), # rosado
        (255, 255, 255)  # blanco
    ]
    for _ in range(55):
        cx_c = rng.randint(65, W - 65)
        cy_c = rng.randint(60, H - 60)
        color_c = rng.choice(colores_confeti)
        if rng.choice([True, False]):
            cv2.circle(img, (cx_c, cy_c), rng.randint(3, 6), color_c, -1)
        else:
            cv2.rectangle(img, (cx_c, cy_c), (cx_c + 8, cy_c + 5), color_c, -1)

    cv2.rectangle(img, (35, 35), (W - 35, H - 35), (50, 210, 90), 4)
    cv2.rectangle(img, (48, 48), (W - 48, H - 48), (0, 215, 255), 1)

    cx, cy = W // 2, 145
    oro = (0, 215, 255)
    oro_oscuro = (0, 165, 215)
    brillo = (140, 245, 255)

    cv2.ellipse(img, (cx - 42, cy - 5), (18, 26), 0, 90, 270, oro_oscuro, 5)
    cv2.ellipse(img, (cx + 42, cy - 5), (18, 26), 0, -90, 90, oro_oscuro, 5)

    copa = np.array([
        [cx - 42, cy - 35],
        [cx + 42, cy - 35],
        [cx + 26, cy + 25],
        [cx - 26, cy + 25]
    ], np.int32)
    cv2.fillPoly(img, [copa], oro)
    cv2.polylines(img, [copa], True, oro_oscuro, 2)

    cv2.line(img, (cx - 26, cy - 25), (cx - 18, cy + 12), brillo, 3)

    cv2.rectangle(img, (cx - 8, cy + 25), (cx + 8, cy + 52), oro_oscuro, -1)
    cv2.rectangle(img, (cx - 32, cy + 52), (cx + 32, cy + 68), (40, 60, 90), -1)
    cv2.rectangle(img, (cx - 32, cy + 52), (cx + 32, cy + 68), oro, 2)

    for i in range(3):
        color_v = (0, 0, 255) if i < vidas_restantes else (65, 85, 65)
        dibujar_corazon(img, (W // 2 - 45) + i * 45, 248, 16, color_v)

    def centrar_texto(texto, y_pos, escala, color, grosor):
        (tw_txt, _), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, escala, grosor)
        x_pos = (W - tw_txt) // 2
        cv2.putText(img, texto, (x_pos + 3, y_pos + 3), cv2.FONT_HERSHEY_SIMPLEX, escala, (10, 20, 10), grosor + 1)
        cv2.putText(img, texto, (x_pos, y_pos), cv2.FONT_HERSHEY_SIMPLEX, escala, color, grosor)

    centrar_texto("GANASTEEE! encontraste el tesoro wuju", 328, 1.3, (0, 225, 255), 3)
    centrar_texto(f"y solo te tomo {pasos_logrados} pasos!", 385, 0.85, (235, 255, 235), 2)

    cv2.rectangle(img, (210, 425), (W - 210, 473), (32, 65, 32), -1)
    cv2.rectangle(img, (210, 425), (W - 210, 473), (80, 230, 120), 1)
    centrar_texto("presiona W, A, S, D o reinicia para jugar otro nivel", 455, 0.65, (200, 255, 210), 2)

    return img

# --- ENDPOINT 3: Generador de imagen con OpenCV y laberinto aleatorio ---
def generar_imagen(request):
    ancho_celda = 30
    alto_celda = 15
    ps = PersonajeSeleccionado.objects.first()
    if not ps or not ps.seleccionado:
        return HttpResponse("No hay personaje seleccionado", status=400)
        
    p = ps.seleccionado
    clave = request.GET.get("tecla", "").lower()

    if 'laberinto' not in request.session or request.GET.get("nuevo_juego") == "1":
        request.session['laberinto'] = crear_matriz_laberinto(ancho_celda, alto_celda)
        cols = len(request.session['laberinto'][0])
        filas = len(request.session['laberinto'])
        request.session['pos_x'] = int(W / cols) + 4
        request.session['pos_y'] = int(LAB_H / filas) + HUD_H + 4
        request.session['vidas'] = 3
        request.session['pasos'] = 0
        request.session['rastro'] = []

    laberinto_grid = request.session['laberinto']
    cols = len(laberinto_grid[0])
    filas = len(laberinto_grid)
    vidas = request.session.get('vidas', 3)
    pasos = request.session.get('pasos', 0)
    rastro = request.session.get('rastro', [])

    cell_w = W / cols
    cell_h = LAB_H / filas

    w_pers = max(10, int(cell_w) - 8)
    h_pers = max(10, int(cell_h) - 8)

    tw = max(14, int(cell_w) - 6)
    th = max(14, int(cell_h) - 6)
    tx = int((cols - 2) * cell_w) + 3
    ty = int((filas - 2) * cell_h) + HUD_H + 3

    try:
        personaje = cv2.imread(PATH + p.imagen.url)
        personaje = cv2.resize(personaje, (w_pers, h_pers))
    except Exception:
        personaje = np.zeros((h_pers, w_pers, 3), dtype=np.uint8)

    x = request.session.get('pos_x', int(cell_w) + 4)
    y = request.session.get('pos_y', int(LAB_H / filas) + HUD_H + 4)

    if clave in ["w", "a", "s", "d"]:
        rastro.append((x + w_pers // 2, y + h_pers // 2))
        if len(rastro) > 8:
            rastro.pop(0)
        request.session['rastro'] = rastro

        pasos += 1
        request.session['pasos'] = pasos

        col_actual = int((x + w_pers / 2) // cell_w)
        fila_actual = int(((y - HUD_H) + h_pers / 2) // cell_h)

        if clave == "w":
            fila_actual -= 1
        elif clave == "s":
            fila_actual += 1
        elif clave == "a":
            col_actual -= 1
        elif clave == "d":
            col_actual += 1

        x = int(col_actual * cell_w + (cell_w - w_pers) / 2)
        y = int(fila_actual * cell_h + HUD_H + (cell_h - h_pers) / 2)
    herido = False

    if tocar_pared(x, y, w_pers, h_pers, laberinto_grid):
        vidas -= 1

        request.session['vidas'] = vidas
        request.session['rastro'] = []
        
        x = int(cell_w) + 4
        y = int(LAB_H / filas) + HUD_H + 4
        request.session['pos_x'] = x
        request.session['pos_y'] = y
        p.x = x
        p.y = y
        p.save()

        if vidas <= 0:
            pasos_finales = pasos
            request.session['vidas'] = 3
            request.session['pasos'] = 0

            img_game_over = dibujar_pantalla_derrota(pasos_finales)
            ok, buffer = cv2.imencode(".jpg", img_game_over)
            return HttpResponse(buffer.tobytes(), content_type="image/jpeg")
        else:
            herido = True

    x = max(0, min(int(x), W - w_pers))
    y = max(HUD_H, min(int(y), H - h_pers))

    if toco_tesoro(x, y, w_pers, h_pers, tx, ty, tw, th):
        pasos_finales = pasos
        vidas_finales = vidas

        request.session['laberinto'] = crear_matriz_laberinto(ancho_celda, alto_celda)
        request.session['pos_x'] = int(cell_w + (cell_w - w_pers) / 2)
        request.session['pos_y'] = int(cell_h + HUD_H + (cell_h - h_pers) / 2)
        request.session['vidas'] = 3
        request.session['pasos'] = 0
        request.session['rastro'] = []

        img_win = dibujar_pantalla_victoria(pasos_finales, vidas_finales)
        ok, buffer = cv2.imencode(".jpg", img_win)
        return HttpResponse(buffer.tobytes(), content_type="image/jpeg")

    request.session['pos_x'] = x
    request.session['pos_y'] = y
    p.x = x
    p.y = y
    p.save()

    img = np.full((H, W, 3), (245, 245, 250), dtype=np.uint8)
    
    for idx, (rx, ry) in enumerate(rastro):
        radio_punto = max(2, int((idx + 1) * 0.6))
        cv2.circle(img, (rx, ry), radio_punto, (215, 190, 235), -1)

    dibujar_laberinto_en_imagen(img, laberinto_grid)
    dibujar_tesoro(img, tx, ty, tw, th)
    personaje = cv2.resize(personaje, (w_pers, h_pers))
    img[y:y+h_pers, x:x+w_pers] = personaje

    cv2.rectangle(img, (0, 0), (W, HUD_H), (22, 24, 34), -1)
    cv2.line(img, (0, HUD_H - 1), (W, HUD_H - 1), (79, 70, 229), 2)

    cv2.putText(img, "VIDAS:", (20, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
    for i in range(3):
        color_vida = (0, 0, 255) if i < vidas else (75, 75, 90)
        dibujar_corazon(img, 118 + i * 36, 22, 16, color_vida)

    if herido:
        cv2.rectangle(img, (0, HUD_H), (W - 1, H - 1), (0, 0, 255), 10)
        cv2.putText(img, f"CHOCASTE! Te quedan {vidas} vida(s)", (340, 31),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.68, (80, 80, 255), 2)
    else:
        cv2.putText(img, f"jugador: {p.nombre.upper()}", (380, 31),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (200, 200, 230), 2)

    cv2.putText(img, f"pasos: {pasos}", (830, 31),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (100, 230, 255), 2)

    ok, buffer = cv2.imencode(".jpg", img)
    return HttpResponse(buffer.tobytes(), content_type="image/jpeg")
   

def tocar_pared(x, y, w_pers, h_pers, grid):
    filas = len(grid)
    cols = len(grid[0])
    cell_w = W / cols
    cell_h = LAB_H / filas
    pad = 4

    margen = 4
    px1, py1 = x + margen, y + margen
    px2, py2 = x + w_pers - margen, y + h_pers - margen

    if px1 < 0 or px2 > W or py1 < HUD_H or py2 > H:
        return True

    col_min = max(0, int(px1 // cell_w))
    col_max = min(cols - 1, int(px2 // cell_w))
    fila_min = max(0, int((py1 - HUD_H) // cell_h))
    fila_max = min(filas - 1, int((py2 - HUD_H) // cell_h))

    for f in range(fila_min, fila_max + 1):
        for c in range(col_min, col_max + 1):
            if grid[f][c] == 1:
                wx1 = int(c * cell_w) + pad
                wy1 = int(f * cell_h) + HUD_H + pad
                wx2 = int((c + 1) * cell_w) - pad
                wy2 = int((f + 1) * cell_h) + HUD_H - pad

                if px1 < wx2 and px2 > wx1 and py1 < wy2 and py2 > wy1:
                    return True

    return False

# --- ENDPOINT 4: Tablero de juego (Vista HTML) ---
def tablero(request):
    ps = PersonajeSeleccionado.objects.first()
    personaje_seleccionado = None
    if ps and ps.seleccionado:
        personaje_seleccionado = {
            "nombre": ps.seleccionado.nombre,
            "imagen_url": ps.seleccionado.imagen.url
        }
    return render(request, "tablero.html", {
        "personaje_seleccionado": personaje_seleccionado
    })