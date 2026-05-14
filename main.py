import cv2
import numpy as np
import tkinter as tk
from tkinter import messagebox
import os
import pygame
from scipy.io import wavfile
import math

# --- FUNCOES DE APOIO ---

def atualizar_status(mensagem):
    try:
        status_var.set(f"Status: {mensagem}")
    except:
        pass

def loop_camera(cap, nome_janela, processar_frame):
    """Loop generico de camera. Fecha com 'q' ou clicando no X da janela."""
    cv2.namedWindow(nome_janela, cv2.WINDOW_NORMAL)
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame = processar_frame(frame)
        if frame is not None:
            cv2.imshow(nome_janela, frame)
        tecla = cv2.waitKey(1) & 0xFF
        # Fecha com Q ou se a janela foi fechada pelo X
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
        [-lx/2, -ly/2,   0],
        [ lx/2, -ly/2,   0],
        [ lx/2,  ly/2,   0],
        [-lx/2,  ly/2,   0],
        [-lx/2, -ly/2,  -lz],
        [ lx/2, -ly/2,  -lz],
        [ lx/2,  ly/2,  -lz],
        [-lx/2,  ly/2,  -lz],
    ], dtype=np.float32)

    faces = [
        ([4, 5, 6, 7], (0, 180, 255)),
        ([0, 1, 5, 4], (0, 210, 80)),
        ([1, 2, 6, 5], (210, 80, 0)),
        ([2, 3, 7, 6], (0, 80, 220)),
        ([3, 0, 4, 7], (200, 0, 200)),
        ([0, 1, 2, 3], (30, 30, 30)),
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
                    camera_matrix = np.array([
                        [w, 0, w / 2],
                        [0, w, h / 2],
                        [0, 0,     1]
                    ], dtype=np.float64)
                    dist_coeffs = np.zeros((4, 1))

                    sucesso, rvec, tvec = cv2.solvePnP(
                        objPoints, cantos[i][0], camera_matrix, dist_coeffs
                    )

                    if sucesso:
                        pts_2d, _ = cv2.projectPoints(
                            cubo_vertices, rvec, tvec, camera_matrix, dist_coeffs
                        )
                        pts_2d = pts_2d.reshape(-1, 2).astype(int)

                        def prof_media(face_indices):
                            pts3d = np.array([cubo_vertices[vi] for vi in face_indices])
                            centro = pts3d.mean(axis=0).reshape(3, 1)
                            R, _ = cv2.Rodrigues(rvec)
                            return (R @ centro + tvec)[2][0]

                        faces_ordenadas = sorted(faces, key=lambda f: -prof_media(f[0]))

                        for face_indices, cor in faces_ordenadas:
                            pontos = np.array([pts_2d[vi] for vi in face_indices])
                            cv2.fillPoly(frame, [pontos], cor)

                        for a, b in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]:
                            cv2.line(frame, tuple(pts_2d[a]), tuple(pts_2d[b]), (0, 0, 0), 2)
        return frame

    loop_camera(cap, 'Ocarina Virtual', processar)
    atualizar_status("Aguardando selecao...")

# --- REQUISITO 3C: RV SEM MARCADORES ---

def executar_realidade_virtual():
    atualizar_status("RV Ativa - Mostre sua mao aberta para a camera. [Q] para sair.")
    cap = cv2.VideoCapture(0)

    vertices = np.array([[-1,-1,-1], [1,-1,-1], [1,1,-1], [-1,1,-1],
                        [-1,-1,1], [1,-1,1], [1,1,1], [-1,1,1]])
    arestas = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
    angulo = 0

    def processar(frame):
        nonlocal angulo
        frame = cv2.flip(frame, 1)
        blur = cv2.GaussianBlur(frame, (3, 3), 0)
        ycrcb = cv2.cvtColor(blur, cv2.COLOR_BGR2YCrCb)
        mask = cv2.inRange(ycrcb, np.array([0, 133, 77], dtype=np.uint8), np.array([255, 173, 127], dtype=np.uint8))
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.erode(mask, kernel, iterations=1)
        mask = cv2.dilate(mask, kernel, iterations=2)
        contornos, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if contornos:
            maior_c = max(contornos, key=cv2.contourArea)
            if cv2.contourArea(maior_c) > 3000:
                M = cv2.moments(maior_c)
                if M['m00'] != 0:
                    cx, cy = int(M['m10']/M['m00']), int(M['m01']/M['m00'])
                    escala = int(math.sqrt(cv2.contourArea(maior_c)) * 0.4)
                    angulo += 0.05
                    cos_a, sin_a = math.cos(angulo), math.sin(angulo)
                    pts_2d = []
                    for v in vertices:
                        x = v[0]*cos_a - v[2]*sin_a
                        z = v[0]*sin_a + v[2]*cos_a
                        y = v[1]*cos_a - z*sin_a
                        pts_2d.append((int(cx + x*escala), int(cy + y*escala)))
                    for s, e in arestas:
                        cv2.line(frame, pts_2d[s], pts_2d[e], (0, 255, 255), 2)
                    cv2.circle(frame, (cx, cy), 5, (0, 0, 255), -1)
        return frame

    loop_camera(cap, 'RV por Deteccao de Pele', processar)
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
                     ("3. RV sem Marcadores", executar_realidade_virtual)]:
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