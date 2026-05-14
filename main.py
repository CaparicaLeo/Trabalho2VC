import cv2
import numpy as np
import tkinter as tk
import os
import pygame
from scipy.io import wavfile
import math
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
from mediapipe.tasks.python.vision import HandLandmarkerOptions
import urllib.request

# --- FUNCOES DE APOIO ---

def atualizar_status(mensagem):
    try:
        status_var.set(f"Status: {mensagem}")
    except:
        pass

def loop_camera(cap, nome_janela, processar_frame):
    cv2.namedWindow(nome_janela, cv2.WINDOW_NORMAL)
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame = processar_frame(frame)
        if frame is not None:
            cv2.imshow(nome_janela, frame)
        tecla = cv2.waitKey(1) & 0xFF
        if tecla == ord('q') or cv2.getWindowProperty(nome_janela, cv2.WND_PROP_VISIBLE) < 1:
            break
    cap.release()
    cv2.destroyAllWindows()

# --- REQUISITO 3A: METROLOGIA ---

def executar_metrologia():
    atualizar_status("Metrologia Ativa - Posicione dois marcadores. [Q] para sair.")
    cap = cv2.VideoCapture(0)
    dicionario_aruco = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)
    parametros = cv2.aruco.DetectorParameters()
    detector = cv2.aruco.ArucoDetector(dicionario_aruco, parametros)

    tamanho_marcador_cm = 4.6
    objPoints = np.array([[-tamanho_marcador_cm/2,  tamanho_marcador_cm/2, 0],
                          [ tamanho_marcador_cm/2,  tamanho_marcador_cm/2, 0],
                          [ tamanho_marcador_cm/2, -tamanho_marcador_cm/2, 0],
                          [-tamanho_marcador_cm/2, -tamanho_marcador_cm/2, 0]], dtype=np.float32)

    def processar(frame):
        cantos, ids, _ = detector.detectMarkers(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        if ids is not None:
            cv2.aruco.drawDetectedMarkers(frame, cantos, ids)
            posicoes_3d, centros_2d = [], []
            for i in range(len(ids)):
                sucesso, rvec, tvec = cv2.solvePnP(objPoints, cantos[i][0],
                                                 np.array([[frame.shape[1], 0, frame.shape[1]/2],
                                                           [0, frame.shape[1], frame.shape[0]/2],
                                                           [0, 0, 1]]), None)
                if sucesso:
                    posicoes_3d.append(tvec)
                    centros_2d.append((int(cantos[i][0][:,0].mean()), int(cantos[i][0][:,1].mean())))
            if len(posicoes_3d) >= 2:
                dist = np.linalg.norm(posicoes_3d[0] - posicoes_3d[1])
                cv2.line(frame, centros_2d[0], centros_2d[1], (0, 255, 255), 2)
                cv2.putText(frame, f"{dist:.1f} cm", centros_2d[0], cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        return frame

    loop_camera(cap, 'Modulo de Metrologia', processar)
    atualizar_status("Aguardando selecao...")

# --- REQUISITO 3B: OCARINA ---

def gerar_sons_ocarina():
    if not os.path.exists("sons"): os.makedirs("sons")
    taxa = 44100
    t = np.linspace(0, 1.0, taxa, False)
    freqs = {"do": 523.25, "re": 587.33, "mi": 659.25, "fa": 698.46}
    for nome, f in freqs.items():
        caminho = f"sons/{nome}.wav"
        if not os.path.exists(caminho):
            som = np.sin(f * t * 2 * np.pi)
            wavfile.write(caminho, taxa, np.int16(som * 32767))

def executar_ocarina():
    atualizar_status("Ocarina Ativa - Cubra os furos para tocar. [Q] para sair.")
    gerar_sons_ocarina()
    pygame.mixer.init()
    sons = {3: pygame.mixer.Sound("sons/do.wav"), 4: pygame.mixer.Sound("sons/re.wav"),
            5: pygame.mixer.Sound("sons/mi.wav"), 6: pygame.mixer.Sound("sons/fa.wav")}

    cap = cv2.VideoCapture(0)
    dicionario = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)
    detector = cv2.aruco.ArucoDetector(dicionario)

    tamanho_marcador_cm = 4.6
    lx = tamanho_marcador_cm * 1.8
    ly = tamanho_marcador_cm * 0.9
    lz = tamanho_marcador_cm * 1.2

    objPoints = np.array([
        [-tamanho_marcador_cm/2,  tamanho_marcador_cm/2, 0],
        [ tamanho_marcador_cm/2,  tamanho_marcador_cm/2, 0],
        [ tamanho_marcador_cm/2, -tamanho_marcador_cm/2, 0],
        [-tamanho_marcador_cm/2, -tamanho_marcador_cm/2, 0]
    ], dtype=np.float32)

    cubo_vertices = np.array([
        [-lx/2, -ly/2,   0], [ lx/2, -ly/2,   0],
        [ lx/2,  ly/2,   0], [-lx/2,  ly/2,   0],
        [-lx/2, -ly/2,  -lz], [ lx/2, -ly/2,  -lz],
        [ lx/2,  ly/2,  -lz], [-lx/2,  ly/2,  -lz],
    ], dtype=np.float32)

    faces = [
        ([4,5,6,7], (0,180,255)), ([0,1,5,4], (0,210,80)),
        ([1,2,6,5], (210,80,0)), ([2,3,7,6], (0,80,220)),
        ([3,0,4,7], (200,0,200)), ([0,1,2,3], (30,30,30)),
    ]

    def processar(frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cantos, ids, _ = detector.detectMarkers(gray)
        if ids is not None:
            ids_presentes = ids.flatten()
            cv2.aruco.drawDetectedMarkers(frame, cantos, ids)
            if 2 in ids_presentes:
                for id_furo, som in sons.items():
                    if id_furo not in ids_presentes:
                        som.play()
            for i, id_val in enumerate(ids_presentes):
                if id_val == 2:
                    h, w = frame.shape[:2]
                    camera_matrix = np.array([[w,0,w/2],[0,w,h/2],[0,0,1]], dtype=np.float64)
                    dist_coeffs = np.zeros((4,1))
                    sucesso, rvec, tvec = cv2.solvePnP(objPoints, cantos[i][0], camera_matrix, dist_coeffs)
                    if sucesso:
                        pts_2d, _ = cv2.projectPoints(cubo_vertices, rvec, tvec, camera_matrix, dist_coeffs)
                        pts_2d = pts_2d.reshape(-1,2).astype(int)
                        def prof_media(fi):
                            c = np.array([cubo_vertices[vi] for vi in fi]).mean(axis=0).reshape(3,1)
                            R, _ = cv2.Rodrigues(rvec)
                            return (R @ c + tvec)[2][0]
                        for face_indices, cor in sorted(faces, key=lambda f: -prof_media(f[0])):
                            cv2.fillPoly(frame, [np.array([pts_2d[vi] for vi in face_indices])], cor)
                        for a,b in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]:
                            cv2.line(frame, tuple(pts_2d[a]), tuple(pts_2d[b]), (0,0,0), 2)
        return frame

    loop_camera(cap, 'Ocarina Virtual', processar)
    atualizar_status("Aguardando selecao...")

# --- REQUISITO 3C: RV - CUBO SOBRE A PALMA ---

MODEL_PATH = "hand_landmarker.task"
MODEL_URL  = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"

def baixar_modelo():
    if not os.path.exists(MODEL_PATH):
        atualizar_status("Baixando modelo... aguarde.")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)

def executar_realidade_virtual():
    atualizar_status("Preparando modelo... aguarde.")
    try:
        baixar_modelo()
    except Exception as e:
        atualizar_status(f"Erro ao baixar modelo: {e}")
        return

    cap = cv2.VideoCapture(0)

    base_options = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
    options = HandLandmarkerOptions(
        base_options=base_options,
        running_mode=mp_vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    landmarker = mp_vision.HandLandmarker.create_from_options(options)
    timestamp_ms = 0

    atualizar_status("RV Ativa - Mostre sua mao aberta. [Q] para sair.")

    # Landmarks da palma:
    # 0  = pulso
    # 5  = base indicador
    # 9  = base medio
    # 13 = base anelar
    # 17 = base mindinho
    PALMA_IDS = [0, 5, 9, 13, 17]

    # Conexoes para desenhar o contorno da palma
    PALMA_CONEXOES = [(0,1),(1,2),(2,3),(3,4),(4,0)]  

    def desenhar_cubo_palma(frame, lms, w, h):
        # Pontos da palma em pixels
        pts = np.array([[lms[i].x * w, lms[i].y * h] for i in PALMA_IDS], dtype=np.float32)

        # Centro da palma = media dos 5 pontos
        centro = pts.mean(axis=0)

        # Eixo horizontal da palma: base_indicador -> base_mindinho
        eixo_x = pts[4] - pts[1]  # p17 - p5
        largura_palma = np.linalg.norm(eixo_x)
        eixo_x_norm = eixo_x / (largura_palma + 1e-6)

        # Eixo vertical da palma: pulso -> base_medio
        eixo_y = pts[2] - pts[0]  # p9 - p0
        altura_palma = np.linalg.norm(eixo_y)
        eixo_y_norm = eixo_y / (altura_palma + 1e-6)

        # Espessura do cubo = 30% da altura da palma
        espessura = altura_palma * 0.30

        # 8 vertices do cubo alinhados com a palma
        # Base (z=0, no plano da palma) e topo (z=espessura, acima da palma)
        metade_x = eixo_x_norm * (largura_palma / 2)
        metade_y = eixo_y_norm * (altura_palma / 2)
        # Deslocamento visual para "altura" (perpendicular ao plano da tela)
        normal_visual = np.array([-eixo_y_norm[1], eixo_y_norm[0]])  # rotacao 90 graus

        def pt(sx, sy, sz):
            p = centro + sx * metade_x + sy * metade_y + sz * normal_visual * espessura
            return (int(p[0]), int(p[1]))

        # Vertices: base (sz=0) e topo (sz=-1 = acima na tela)
        v = [
            pt(-1, -1,  0), pt( 1, -1,  0), pt( 1,  1,  0), pt(-1,  1,  0),  # base 0-3
            pt(-1, -1, -1), pt( 1, -1, -1), pt( 1,  1, -1), pt(-1,  1, -1),  # topo 4-7
        ]

        faces = [
            ([4,5,6,7], (0,180,255)),   # topo - laranja
            ([0,1,5,4], (0,210,80)),    # frente - verde
            ([1,2,6,5], (210,80,0)),    # direita - azul
            ([2,3,7,6], (0,80,220)),    # tras - vermelho
            ([3,0,4,7], (200,0,200)),   # esquerda - roxo
            ([0,1,2,3], (30,30,30)),    # base - escuro
        ]

        # Painter's: faces de baixo primeiro (base antes do topo)
        ordem = [5, 1, 2, 3, 4, 0]
        for idx in ordem:
            face_indices, cor = faces[idx]
            pontos = np.array([v[vi] for vi in face_indices])
            cv2.fillPoly(frame, [pontos], cor)

        # Arestas
        for a, b in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]:
            cv2.line(frame, v[a], v[b], (0,0,0), 2)

        # Desenhar contorno da palma
        for ini, fim in PALMA_CONEXOES:
            p1 = (int(pts[ini][0]), int(pts[ini][1]))
            p2 = (int(pts[fim][0]), int(pts[fim][1]))
            cv2.line(frame, p1, p2, (0,255,255), 1)
        for p in pts:
            cv2.circle(frame, (int(p[0]), int(p[1])), 4, (0,255,255), -1)

    def processar(frame):
        nonlocal timestamp_ms
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        resultado = landmarker.detect_for_video(mp_image, timestamp_ms)
        timestamp_ms += 33

        if resultado.hand_landmarks:
            for hand_landmarks in resultado.hand_landmarks:
                desenhar_cubo_palma(frame, hand_landmarks, w, h)
        else:
            cv2.putText(frame, "Mostre sua mao aberta para a camera",
                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,200,255), 2)
        return frame

    loop_camera(cap, 'RV - Cubo na Palma', processar)
    landmarker.close()
    atualizar_status("Pronto. Selecione uma funcionalidade.")

# --- INTERFACE GRAFICA ---

def iniciar_gui():
    global status_var
    root = tk.Tk()
    root.title("Visao Computacional - Trabalho 2")
    root.geometry("500x450")

    cor_fundo, cor_texto, cor_btn, cor_btn_hover, cor_destaque = "#1E1E1E", "#FFFFFF", "#2D2D30", "#3E3E42", "#007ACC"
    root.configure(bg=cor_fundo)

    frame_header = tk.Frame(root, bg=cor_fundo, pady=15)
    frame_header.pack(fill="x")

    tk.Label(frame_header, text="TRABALHO PRATICO 2", font=("Segoe UI", 20, "bold"), bg=cor_fundo, fg=cor_destaque).pack()
    tk.Label(frame_header, text="Milena Bernardi & Leonardo Caparica", font=("Segoe UI", 11, "italic"), bg=cor_fundo, fg="#CCCCCC").pack()

    frame_botoes = tk.Frame(root, bg=cor_fundo)
    frame_botoes.pack(expand=True)

    btn_style = {"font": ("Segoe UI", 11, "bold"), "fg": cor_texto, "bg": cor_btn, "activebackground": cor_destaque,
                 "activeforeground": cor_texto, "relief": "flat", "width": 32, "height": 2, "cursor": "hand2", "bd": 0}

    def on_enter(e): e.widget['background'] = cor_btn_hover
    def on_leave(e): e.widget['background'] = cor_btn

    for txt, cmd in [("1. Metrologia", executar_metrologia),
                     ("2. Ocarina Virtual 3D", executar_ocarina),
                     ("3. RV - Cubo na Palma", executar_realidade_virtual)]:
        btn = tk.Button(frame_botoes, text=txt, command=cmd, **btn_style)
        btn.pack(pady=8)
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)

    tk.Button(frame_botoes, text="Sair do Sistema", command=root.destroy, font=("Segoe UI", 10, "bold"),
              bg=cor_fundo, fg="#FF5555", relief="flat", cursor="hand2").pack(pady=15)

    status_var = tk.StringVar(value="Status: Sistema Iniciado. Aguardando selecao...")
    tk.Label(root, textvariable=status_var, bd=1, relief="flat", anchor="w", bg=cor_destaque, fg=cor_texto,
             font=("Segoe UI", 9)).pack(side="bottom", fill="x")

    root.mainloop()

if __name__ == "__main__":
    iniciar_gui()