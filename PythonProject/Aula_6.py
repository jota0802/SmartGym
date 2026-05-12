import cv2
import time
import mediapipe as mp
import numpy as np
import serial
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# --- 1. CONFIGURACOES INICIAIS ---
import os
import glob
import platform

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'


def encontrar_porta_arduino():
    """Detecta automaticamente a porta serial do Arduino no Mac, Linux ou Windows."""
    sistema = platform.system()
    if sistema == "Darwin":
        portas = glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/cu.usbserial*')
    elif sistema == "Linux":
        portas = glob.glob('/dev/ttyUSB*') + glob.glob('/dev/ttyACM*')
    else:
        portas = [f'COM{i}' for i in range(3, 20)]
    for porta in portas:
        try:
            s = serial.Serial(porta, 9600, timeout=0.1)
            print(f"Arduino encontrado na porta: {porta}")
            return s
        except:
            continue
    return None


arduino_conectado = False
ser = encontrar_porta_arduino()
if ser:
    arduino_conectado = True
    time.sleep(1)        # Espera o Arduino terminar o boot
    ser.reset_input_buffer()  # Descarta mensagens de inicializacao
    print("Arduino ON - Sistema de Identificacao Pronto!")
else:
    print("Arduino OFF - Apenas modo Convidado disponivel (Tecla 'S')")

# Setup MediaPipe
model_path = 'pose_landmarker_full.task'
base_options = python.BaseOptions(model_asset_path=model_path)
options = vision.PoseLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO
)
detector = vision.PoseLandmarker.create_from_options(options)

# --- 2. CORES DO TEMA ---
COR_FUNDO_PAINEL = (30, 30, 35)
COR_FUNDO_PAINEL_CLARO = (45, 45, 50)
COR_ACENTO = (0, 200, 255)       # amarelo/laranja (BGR)
COR_VERDE = (0, 220, 120)
COR_VERMELHO = (80, 80, 255)
COR_BRANCO = (240, 240, 240)
COR_CINZA = (140, 140, 140)
COR_LINHA_OMBRO = (0, 180, 255)
COR_ESQUELETO = (200, 200, 200)
COR_JOINT_OMBRO = (0, 165, 255)
COR_JOINT_COTOVELO = (0, 220, 120)
COR_JOINT_PULSO = (180, 140, 100)

# --- 3. DATABASE ---
ALUNOS_REGISTRADOS = {
    "4A B9 3B 1B": {"nome": "Lucca", "exercicio": "Desenvolvimento Ombro", "objetivo": 6},
    "B3 22 A1 0C": {"nome": "Ruan", "exercicio": "Desenvolvimento Ombro", "objetivo": 8},
    "BD:84:7A:59": {"nome": "Rodrigo", "exercicio": "Desenvolvimento Ombro", "objetivo": 10},
    "D6:EE:4C:1F": {"nome": "Joao", "exercicio": "Desenvolvimento Ombro", "objetivo": 12},
    "F9:39:53:73": {"nome": "Lucca", "exercicio": "Desenvolvimento Ombro", "objetivo": 6},
}
PERFIL_CONVIDADO = {"nome": "Convidado", "exercicio": "Desenvolvimento Ombro", "objetivo": 5}

# --- 4. ESTADO ---
estado_app = "AGUARDANDO_ID"
perfil_ativo = None
contador_reps = 0
estagio_exercicio = "abaixo"
historico_distancia = []
HISTORICO_MAX = 80
# Buffer de suavizacao para a linha do ombro e cotovelos
SUAVIZACAO_FRAMES = 8
buffer_ombro_y = []
buffer_cotovelo_esq = []
buffer_cotovelo_dir = []
buffer_ombro_esq = []
buffer_ombro_dir = []
buffer_pulso_esq = []
buffer_pulso_dir = []


def suavizar_ponto(buffer, novo_valor, tamanho=SUAVIZACAO_FRAMES):
    """Adiciona valor ao buffer e retorna a media suavizada."""
    buffer.append(novo_valor)
    if len(buffer) > tamanho:
        buffer.pop(0)
    if isinstance(novo_valor, list):
        return [int(np.mean([b[i] for b in buffer])) for i in range(len(novo_valor))]
    return int(np.mean(buffer))


# --- 5. FUNCOES DE DESENHO ---
def desenhar_retangulo_arredondado(img, pt1, pt2, cor, raio=10, espessura=-1):
    """Desenha um retangulo com cantos arredondados."""
    x1, y1 = pt1
    x2, y2 = pt2
    r = min(raio, (x2 - x1) // 2, (y2 - y1) // 2)
    overlay = img.copy()
    # Retangulos internos
    cv2.rectangle(overlay, (x1 + r, y1), (x2 - r, y2), cor, espessura)
    cv2.rectangle(overlay, (x1, y1 + r), (x2, y2 - r), cor, espessura)
    # Cantos
    cv2.ellipse(overlay, (x1 + r, y1 + r), (r, r), 180, 0, 90, cor, espessura)
    cv2.ellipse(overlay, (x2 - r, y1 + r), (r, r), 270, 0, 90, cor, espessura)
    cv2.ellipse(overlay, (x1 + r, y2 - r), (r, r), 90, 0, 90, cor, espessura)
    cv2.ellipse(overlay, (x2 - r, y2 - r), (r, r), 0, 0, 90, cor, espessura)
    cv2.addWeighted(overlay, 0.85, img, 0.15, 0, img)


def desenhar_grafico_cv2(img, dados, x, y, largura, altura):
    """Desenha o grafico de posicao do cotovelo direto no OpenCV."""
    # Fundo do grafico
    overlay = img.copy()
    cv2.rectangle(overlay, (x, y), (x + largura, y + altura), COR_FUNDO_PAINEL, -1)
    cv2.addWeighted(overlay, 0.85, img, 0.15, 0, img)
    cv2.rectangle(img, (x, y), (x + largura, y + altura), COR_FUNDO_PAINEL_CLARO, 1)

    # Titulo do grafico
    cv2.putText(img, "COTOVELO vs LINHA DO OMBRO", (x + 10, y + 18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, COR_CINZA, 1)

    area_y = y + 28
    area_h = altura - 38
    centro_y = area_y + area_h // 2

    # Linha zero (linha do ombro) - tracejada
    for lx in range(x + 5, x + largura - 5, 12):
        cv2.line(img, (lx, centro_y), (min(lx + 6, x + largura - 5), centro_y),
                 COR_LINHA_OMBRO, 1)
    cv2.putText(img, "OMBRO", (x + largura - 55, centro_y - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.3, COR_LINHA_OMBRO, 1)

    # Labels das zonas
    cv2.putText(img, "ACIMA", (x + 5, area_y + 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.3, COR_VERDE, 1)
    cv2.putText(img, "ABAIXO", (x + 5, y + altura - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.3, COR_VERMELHO, 1)

    if len(dados) < 2:
        return

    # Desenhar a linha do grafico
    max_val = 120.0
    pontos = []
    for i, val in enumerate(dados):
        px = x + 5 + int((largura - 10) * i / (HISTORICO_MAX - 1))
        clamped = max(-max_val, min(max_val, val))
        py = centro_y + int((clamped / max_val) * (area_h // 2))
        pontos.append((px, py))

    # Area preenchida (verde acima, vermelho abaixo)
    for i in range(len(pontos) - 1):
        p1 = pontos[i]
        p2 = pontos[i + 1]
        if p1[1] < centro_y and p2[1] < centro_y:
            pts = np.array([p1, p2, (p2[0], centro_y), (p1[0], centro_y)])
            overlay2 = img.copy()
            cv2.fillPoly(overlay2, [pts], COR_VERDE)
            cv2.addWeighted(overlay2, 0.15, img, 0.85, 0, img)

    # Linha principal
    for i in range(len(pontos) - 1):
        cor_seg = COR_VERDE if pontos[i][1] <= centro_y else COR_VERMELHO
        cv2.line(img, pontos[i], pontos[i + 1], cor_seg, 2)

    # Ponto atual (ultimo)
    if pontos:
        ultimo = pontos[-1]
        cor_ponto = COR_VERDE if ultimo[1] <= centro_y else COR_VERMELHO
        cv2.circle(img, ultimo, 4, cor_ponto, -1)
        cv2.circle(img, ultimo, 6, cor_ponto, 1)


def desenhar_hud_lateral(img, nome, exercicio, reps, objetivo, fase, w, h):
    """Desenha o painel lateral direito com info do treino."""
    painel_w = 200
    px = w - painel_w - 10
    py = 10

    # Fundo do painel
    overlay = img.copy()
    cv2.rectangle(overlay, (px, py), (px + painel_w, py + 260), COR_FUNDO_PAINEL, -1)
    cv2.addWeighted(overlay, 0.82, img, 0.18, 0, img)
    cv2.rectangle(img, (px, py), (px + painel_w, py + 260), COR_FUNDO_PAINEL_CLARO, 1)

    # Nome do aluno
    cv2.putText(img, nome.upper(), (px + 15, py + 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, COR_BRANCO, 2)

    # Exercicio
    cv2.putText(img, exercicio, (px + 15, py + 50),
                cv2.FONT_HERSHEY_SIMPLEX, 0.35, COR_CINZA, 1)

    # Separador
    cv2.line(img, (px + 15, py + 60), (px + painel_w - 15, py + 60), COR_FUNDO_PAINEL_CLARO, 1)

    # Contador grande
    cv2.putText(img, "REPETICOES", (px + 15, py + 82),
                cv2.FONT_HERSHEY_SIMPLEX, 0.35, COR_CINZA, 1)
    texto_reps = f"{reps}"
    texto_obj = f"/{objetivo}"
    # Numero grande
    cv2.putText(img, texto_reps, (px + 25, py + 140),
                cv2.FONT_HERSHEY_SIMPLEX, 2.0, COR_BRANCO, 3)
    # Objetivo menor ao lado
    tamanho_reps = cv2.getTextSize(texto_reps, cv2.FONT_HERSHEY_SIMPLEX, 2.0, 3)[0]
    cv2.putText(img, texto_obj, (px + 25 + tamanho_reps[0] + 3, py + 140),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, COR_CINZA, 2)

    # Barra de progresso
    barra_x = px + 15
    barra_y = py + 155
    barra_w = painel_w - 30
    barra_h = 8
    progresso = min(reps / max(objetivo, 1), 1.0)
    cv2.rectangle(img, (barra_x, barra_y), (barra_x + barra_w, barra_y + barra_h),
                  COR_FUNDO_PAINEL_CLARO, -1)
    if progresso > 0:
        fill_w = int(barra_w * progresso)
        cv2.rectangle(img, (barra_x, barra_y), (barra_x + fill_w, barra_y + barra_h),
                      COR_VERDE, -1)

    porcentagem = f"{int(progresso * 100)}%"
    cv2.putText(img, porcentagem, (barra_x + barra_w - 30, barra_y + barra_h + 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.35, COR_CINZA, 1)

    # Separador
    cv2.line(img, (px + 15, py + 185), (px + painel_w - 15, py + 185), COR_FUNDO_PAINEL_CLARO, 1)

    # Status da fase
    cv2.putText(img, "FASE ATUAL", (px + 15, py + 207),
                cv2.FONT_HERSHEY_SIMPLEX, 0.35, COR_CINZA, 1)

    if fase == "acima":
        cor_fase = COR_VERDE
        txt_fase = "ACIMA"
        # Seta para cima
        seta_cx = px + 30
        seta_cy = py + 237
        pts_seta = np.array([(seta_cx, seta_cy - 8), (seta_cx - 6, seta_cy + 4),
                             (seta_cx + 6, seta_cy + 4)])
        cv2.fillPoly(img, [pts_seta], cor_fase)
    else:
        cor_fase = COR_VERMELHO
        txt_fase = "ABAIXO"
        # Seta para baixo
        seta_cx = px + 30
        seta_cy = py + 237
        pts_seta = np.array([(seta_cx, seta_cy + 4), (seta_cx - 6, seta_cy - 8),
                             (seta_cx + 6, seta_cy - 8)])
        cv2.fillPoly(img, [pts_seta], cor_fase)

    cv2.putText(img, txt_fase, (px + 48, py + 243),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, cor_fase, 2)


def desenhar_esqueleto(frame, ombro_esq, ombro_dir, cotovelo_esq, cotovelo_dir,
                       pulso_esq, pulso_dir, linha_ombro_y, w):
    """Desenha o esqueleto e a linha de referencia do ombro."""
    # Linhas do esqueleto (bracos)
    cv2.line(frame, tuple(ombro_esq), tuple(cotovelo_esq), COR_ESQUELETO, 2)
    cv2.line(frame, tuple(cotovelo_esq), tuple(pulso_esq), COR_ESQUELETO, 2)
    cv2.line(frame, tuple(ombro_dir), tuple(cotovelo_dir), COR_ESQUELETO, 2)
    cv2.line(frame, tuple(cotovelo_dir), tuple(pulso_dir), COR_ESQUELETO, 2)
    cv2.line(frame, tuple(ombro_esq), tuple(ombro_dir), COR_ESQUELETO, 2)

    # Joints
    for p in [ombro_esq, ombro_dir]:
        cv2.circle(frame, tuple(p), 7, COR_JOINT_OMBRO, -1)
        cv2.circle(frame, tuple(p), 9, COR_JOINT_OMBRO, 1)
    for p in [cotovelo_esq, cotovelo_dir]:
        cv2.circle(frame, tuple(p), 7, COR_JOINT_COTOVELO, -1)
        cv2.circle(frame, tuple(p), 9, COR_JOINT_COTOVELO, 1)
    for p in [pulso_esq, pulso_dir]:
        cv2.circle(frame, tuple(p), 5, COR_JOINT_PULSO, -1)
        cv2.circle(frame, tuple(p), 7, COR_JOINT_PULSO, 1)

    # Linha de referencia do ombro (tracejada, de ponta a ponta)
    margem = 60
    x_ini = max(0, min(ombro_esq[0], ombro_dir[0]) - margem)
    x_fim = min(w - 210, max(ombro_esq[0], ombro_dir[0]) + margem)
    for lx in range(x_ini, x_fim, 18):
        x_end = min(lx + 9, x_fim)
        cv2.line(frame, (lx, linha_ombro_y), (x_end, linha_ombro_y), COR_LINHA_OMBRO, 2)


# --- 6. LOOP PRINCIPAL ---
cap = cv2.VideoCapture(0)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    tecla = cv2.waitKey(1) & 0xFF

    # --- ESTADO: AGUARDANDO ID ---
    if estado_app == "AGUARDANDO_ID":
        if arduino_conectado and ser.in_waiting > 0:
            try:
                raw = ser.readline().decode('utf-8', errors='ignore').strip()
            except:
                raw = ""

            if raw:
                # Limpa prefixos comuns do Arduino (ex: "Tag detectada! UID: ")
                if "UID:" in raw:
                    raw = raw.split("UID:")[-1].strip()

                # Normaliza separadores: aceita tanto ":" quanto " "
                id_tentativas = [raw, raw.replace(":", " "), raw.replace(" ", ":")]

                identificado = False
                for id_lido in id_tentativas:
                    if id_lido in ALUNOS_REGISTRADOS:
                        perfil_ativo = ALUNOS_REGISTRADOS[id_lido]
                        print(f"Aluno Identificado: {perfil_ativo['nome']} (UID: {id_lido})")
                        historico_distancia, contador_reps, estado_app = [], 0, "TREINO_EM_CURSO"
                        estagio_exercicio = "abaixo"
                        identificado = True
                        break

                if not identificado and len(raw) > 5:
                    # So loga se parece um UID real (ignora mensagens de boot)
                    print(f"UID recebido mas nao cadastrado: '{raw}'")

        if tecla == ord('s'):
            perfil_ativo = PERFIL_CONVIDADO
            print("Iniciando como Aluno Convidado.")
            historico_distancia, contador_reps, estado_app = [], 0, "TREINO_EM_CURSO"
            estagio_exercicio = "abaixo"

        # Tela de espera clean
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)

        # Caixa central
        box_w, box_h = 420, 140
        bx = (w - box_w) // 2
        by = (h - box_h) // 2
        desenhar_retangulo_arredondado(frame, (bx, by), (bx + box_w, by + box_h),
                                       COR_FUNDO_PAINEL, raio=12)
        cv2.rectangle(frame, (bx, by), (bx + box_w, by + box_h), COR_FUNDO_PAINEL_CLARO, 1)

        # Titulo
        cv2.putText(frame, "SMART GYM", (bx + 30, by + 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, COR_ACENTO, 2)
        cv2.putText(frame, "Desenvolvimento de Ombro", (bx + 30, by + 65),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, COR_BRANCO, 1)

        # Linha separadora
        cv2.line(frame, (bx + 30, by + 78), (bx + box_w - 30, by + 78),
                 COR_FUNDO_PAINEL_CLARO, 1)

        # Instrucoes
        cv2.putText(frame, "Aproxime o cartao RFID", (bx + 30, by + 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, COR_CINZA, 1)
        cv2.putText(frame, "ou pressione [S] para modo convidado", (bx + 30, by + 120),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, COR_CINZA, 1)

    # --- ESTADO: TREINO EM CURSO ---
    elif estado_app == "TREINO_EM_CURSO":
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        resultado = detector.detect_for_video(mp_image, int(time.time() * 1000))

        if resultado.pose_landmarks:
            marcos = resultado.pose_landmarks[0]

            # Landmarks crus
            ombro_esq_raw = [int(marcos[11].x * w), int(marcos[11].y * h)]
            ombro_dir_raw = [int(marcos[12].x * w), int(marcos[12].y * h)]
            cotovelo_esq_raw = [int(marcos[13].x * w), int(marcos[13].y * h)]
            cotovelo_dir_raw = [int(marcos[14].x * w), int(marcos[14].y * h)]
            pulso_esq_raw = [int(marcos[15].x * w), int(marcos[15].y * h)]
            pulso_dir_raw = [int(marcos[16].x * w), int(marcos[16].y * h)]

            # Suavizacao temporal (media dos ultimos N frames)
            ombro_esq = suavizar_ponto(buffer_ombro_esq, ombro_esq_raw)
            ombro_dir = suavizar_ponto(buffer_ombro_dir, ombro_dir_raw)
            cotovelo_esq = suavizar_ponto(buffer_cotovelo_esq, cotovelo_esq_raw)
            cotovelo_dir = suavizar_ponto(buffer_cotovelo_dir, cotovelo_dir_raw)
            pulso_esq = suavizar_ponto(buffer_pulso_esq, pulso_esq_raw)
            pulso_dir = suavizar_ponto(buffer_pulso_dir, pulso_dir_raw)

            linha_ombro_y_raw = (ombro_esq[1] + ombro_dir[1]) // 2
            linha_ombro_y = suavizar_ponto(buffer_ombro_y, linha_ombro_y_raw)

            dist_esq = cotovelo_esq[1] - linha_ombro_y
            dist_dir = cotovelo_dir[1] - linha_ombro_y
            dist_media = (dist_esq + dist_dir) / 2

            historico_distancia.append(dist_media)
            if len(historico_distancia) > HISTORICO_MAX:
                historico_distancia.pop(0)

            # Esqueleto
            desenhar_esqueleto(frame, ombro_esq, ombro_dir, cotovelo_esq, cotovelo_dir,
                               pulso_esq, pulso_dir, linha_ombro_y, w)

            # Logica de contagem
            MARGEM_ACIMA = -20
            MARGEM_ABAIXO = 20

            if dist_media < MARGEM_ACIMA and estagio_exercicio == "abaixo":
                estagio_exercicio = "acima"
            if dist_media > MARGEM_ABAIXO and estagio_exercicio == "acima":
                estagio_exercicio = "abaixo"
                contador_reps += 1

            # HUD lateral (painel direito)
            desenhar_hud_lateral(frame, perfil_ativo['nome'], perfil_ativo['exercicio'],
                                 contador_reps, perfil_ativo['objetivo'],
                                 estagio_exercicio, w, h)

            # Grafico na parte inferior
            graf_h = 120
            graf_y = h - graf_h - 10
            graf_x = 10
            graf_w = w - 230
            desenhar_grafico_cv2(frame, historico_distancia, graf_x, graf_y, graf_w, graf_h)

            if contador_reps >= perfil_ativo['objetivo']:
                estado_app = "TREINO_CONCLUIDO"

        # Controles na tela (durante treino)
        ctrl_y = h - 25
        cv2.putText(frame, "[Q] Sair", (10, ctrl_y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, COR_CINZA, 1)
        cv2.putText(frame, "[R] Reiniciar", (90, ctrl_y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, COR_CINZA, 1)

    # --- ESTADO: TREINO CONCLUIDO ---
    elif estado_app == "TREINO_CONCLUIDO":
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

        # Caixa central de conclusao
        box_w, box_h = 400, 160
        bx = (w - box_w) // 2
        by = (h - box_h) // 2
        desenhar_retangulo_arredondado(frame, (bx, by), (bx + box_w, by + box_h),
                                       COR_FUNDO_PAINEL, raio=12)

        # Checkmark
        cv2.circle(frame, (w // 2, by + 40), 18, COR_VERDE, 2)
        pts_check = np.array([(w // 2 - 8, by + 40), (w // 2 - 2, by + 48),
                              (w // 2 + 10, by + 32)])
        cv2.polylines(frame, [pts_check], False, COR_VERDE, 2)

        cv2.putText(frame, "TREINO CONCLUIDO", (bx + 85, by + 85),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, COR_VERDE, 2)

        info = f"{perfil_ativo['nome']}  -  {contador_reps} repeticoes"
        tam = cv2.getTextSize(info, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
        cv2.putText(frame, info, ((w - tam[0]) // 2, by + 115),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, COR_BRANCO, 1)

        cv2.putText(frame, "Reiniciando em 3s...", (bx + 120, by + 140),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, COR_CINZA, 1)

        cv2.imshow('Smart Gym - Desenvolvimento de Ombro', frame)
        cv2.waitKey(3000)
        estado_app = "AGUARDANDO_ID"

    # Controle global: [R] reinicia para tela inicial
    if tecla == ord('r') and estado_app == "TREINO_EM_CURSO":
        estado_app = "AGUARDANDO_ID"
        perfil_ativo = None
        contador_reps = 0
        estagio_exercicio = "abaixo"
        historico_distancia.clear()
        buffer_ombro_y.clear()
        buffer_cotovelo_esq.clear()
        buffer_cotovelo_dir.clear()
        buffer_ombro_esq.clear()
        buffer_ombro_dir.clear()
        buffer_pulso_esq.clear()
        buffer_pulso_dir.clear()
        print("Treino reiniciado.")

    # Hint de controles na tela de espera
    if estado_app == "AGUARDANDO_ID":
        cv2.putText(frame, "[Q] Sair", (10, h - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, COR_CINZA, 1)

    cv2.imshow('Smart Gym - Desenvolvimento de Ombro', frame)
    if tecla == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
