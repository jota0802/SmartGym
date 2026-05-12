"""
Modulo com a logica de cada exercicio.
Cada exercicio implementa a mesma interface:
  - landmarks_usados(): tupla de indices do MediaPipe Pose
  - extrair_pontos(marcos, w, h): retorna dict com pontos em pixel
  - calcular_metrica(pontos): retorna o valor monitorado (angulo, distancia, etc)
  - margem_acima/abaixo: thresholds para mudanca de fase
  - desenhar(frame, pontos, valor_metrica): desenha skeleton e linha de referencia
"""

import cv2
import numpy as np

# Cores BGR
COR_LINHA_REF = (0, 180, 255)
COR_ESQUELETO = (200, 200, 200)
COR_JOINT_PRINCIPAL = (0, 165, 255)
COR_JOINT_PIVO = (0, 220, 120)
COR_JOINT_SEC = (180, 140, 100)


# ==========================================================
# DESENVOLVIMENTO DE OMBRO (Shoulder Press)
# Logica: cotovelo sobe acima da linha do ombro
# ==========================================================
class DesenvolvimentoOmbro:
    nome = "Desenvolvimento Ombro"
    descricao = "Levante os bracos ate cotovelos passarem acima dos ombros"
    # Para esse exercicio, valores menores (mais negativos) = melhor (cotovelo mais alto)
    # Convencao: dist_media < margem_acima => "acima"
    inverter_logica = False

    @staticmethod
    def landmarks_usados():
        # Ombros 11/12, Cotovelos 13/14, Pulsos 15/16
        return (11, 12, 13, 14, 15, 16)

    @staticmethod
    def extrair_pontos(marcos, w, h):
        return {
            'ombro_esq':    [int(marcos[11].x * w), int(marcos[11].y * h)],
            'ombro_dir':    [int(marcos[12].x * w), int(marcos[12].y * h)],
            'cotovelo_esq': [int(marcos[13].x * w), int(marcos[13].y * h)],
            'cotovelo_dir': [int(marcos[14].x * w), int(marcos[14].y * h)],
            'pulso_esq':    [int(marcos[15].x * w), int(marcos[15].y * h)],
            'pulso_dir':    [int(marcos[16].x * w), int(marcos[16].y * h)],
        }

    @staticmethod
    def calcular_metrica(pontos):
        """Retorna (valor_principal, valor_esq, valor_dir, pontos_referencia)."""
        linha_y = (pontos['ombro_esq'][1] + pontos['ombro_dir'][1]) // 2
        dist_esq = pontos['cotovelo_esq'][1] - linha_y
        dist_dir = pontos['cotovelo_dir'][1] - linha_y
        dist_media = (dist_esq + dist_dir) / 2
        return dist_media, dist_esq, dist_dir, {'linha_y': linha_y}

    @staticmethod
    def fase_acima(metrica, margem_acima):
        return metrica < -margem_acima

    @staticmethod
    def fase_abaixo(metrica, margem_abaixo):
        return metrica > margem_abaixo

    @staticmethod
    def desenhar(frame, pontos, ref):
        h, w = frame.shape[:2]
        # Esqueleto
        cv2.line(frame, tuple(pontos['ombro_esq']), tuple(pontos['cotovelo_esq']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['cotovelo_esq']), tuple(pontos['pulso_esq']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['ombro_dir']), tuple(pontos['cotovelo_dir']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['cotovelo_dir']), tuple(pontos['pulso_dir']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['ombro_esq']), tuple(pontos['ombro_dir']), COR_ESQUELETO, 2)

        for p in [pontos['ombro_esq'], pontos['ombro_dir']]:
            cv2.circle(frame, tuple(p), 7, COR_JOINT_PRINCIPAL, -1)
            cv2.circle(frame, tuple(p), 9, COR_JOINT_PRINCIPAL, 1)
        for p in [pontos['cotovelo_esq'], pontos['cotovelo_dir']]:
            cv2.circle(frame, tuple(p), 7, COR_JOINT_PIVO, -1)
            cv2.circle(frame, tuple(p), 9, COR_JOINT_PIVO, 1)
        for p in [pontos['pulso_esq'], pontos['pulso_dir']]:
            cv2.circle(frame, tuple(p), 5, COR_JOINT_SEC, -1)

        # Linha tracejada do ombro
        linha_y = ref['linha_y']
        margem = 60
        x_ini = max(0, min(pontos['ombro_esq'][0], pontos['ombro_dir'][0]) - margem)
        x_fim = min(w, max(pontos['ombro_esq'][0], pontos['ombro_dir'][0]) + margem)
        for lx in range(x_ini, x_fim, 18):
            cv2.line(frame, (lx, linha_y),
                     (min(lx + 9, x_fim), linha_y),
                     COR_LINHA_REF, 2)


# ==========================================================
# ROSCA DIRETA (Bicep Curl)
# Logica: angulo ombro-cotovelo-pulso. Pequeno = flexionado, grande = estendido.
# ==========================================================
class RoscaDireta:
    nome = "Rosca Direta"
    descricao = "Flexione e estenda os bracos com cotovelos colados ao corpo"

    @staticmethod
    def landmarks_usados():
        return (11, 12, 13, 14, 15, 16)

    @staticmethod
    def extrair_pontos(marcos, w, h):
        return {
            'ombro_esq':    [int(marcos[11].x * w), int(marcos[11].y * h)],
            'ombro_dir':    [int(marcos[12].x * w), int(marcos[12].y * h)],
            'cotovelo_esq': [int(marcos[13].x * w), int(marcos[13].y * h)],
            'cotovelo_dir': [int(marcos[14].x * w), int(marcos[14].y * h)],
            'pulso_esq':    [int(marcos[15].x * w), int(marcos[15].y * h)],
            'pulso_dir':    [int(marcos[16].x * w), int(marcos[16].y * h)],
        }

    @staticmethod
    def _angulo(a, b, c):
        a = np.array(a)
        b = np.array(b)
        c = np.array(c)
        rad = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
        ang = np.abs(rad * 180.0 / np.pi)
        return 360 - ang if ang > 180 else ang

    @staticmethod
    def calcular_metrica(pontos):
        ang_esq = RoscaDireta._angulo(
            pontos['ombro_esq'], pontos['cotovelo_esq'], pontos['pulso_esq']
        )
        ang_dir = RoscaDireta._angulo(
            pontos['ombro_dir'], pontos['cotovelo_dir'], pontos['pulso_dir']
        )
        # Para Rosca, o "valor" e o angulo medio.
        # Usamos a mesma convencao: valor pequeno = "acima" (flexionado), grande = "abaixo" (estendido)
        # Para encaixar no protocolo de margem_acima/abaixo, usamos (angulo - 90)
        # Flexionado ~30-50, Estendido ~150-170
        # Vamos transformar: metric = angulo - 90; flexionado fica negativo, estendido positivo
        ang_medio = (ang_esq + ang_dir) / 2
        metrica = ang_medio - 90  # encaixa no protocolo
        return metrica, ang_esq - 90, ang_dir - 90, {'ang_medio': ang_medio}

    @staticmethod
    def fase_acima(metrica, margem_acima):
        # "acima" = flexionado (angulo pequeno) -> metrica < -margem
        return metrica < -margem_acima * 1.5  # convertendo px para graus aprox

    @staticmethod
    def fase_abaixo(metrica, margem_abaixo):
        # "abaixo" = estendido (angulo grande) -> metrica > +margem
        return metrica > margem_abaixo * 1.5

    @staticmethod
    def desenhar(frame, pontos, ref):
        # Esqueleto
        cv2.line(frame, tuple(pontos['ombro_esq']), tuple(pontos['cotovelo_esq']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['cotovelo_esq']), tuple(pontos['pulso_esq']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['ombro_dir']), tuple(pontos['cotovelo_dir']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['cotovelo_dir']), tuple(pontos['pulso_dir']), COR_ESQUELETO, 2)

        for p in [pontos['ombro_esq'], pontos['ombro_dir']]:
            cv2.circle(frame, tuple(p), 7, COR_JOINT_PRINCIPAL, -1)
        for p in [pontos['cotovelo_esq'], pontos['cotovelo_dir']]:
            cv2.circle(frame, tuple(p), 7, COR_JOINT_PIVO, -1)
        for p in [pontos['pulso_esq'], pontos['pulso_dir']]:
            cv2.circle(frame, tuple(p), 5, COR_JOINT_SEC, -1)

        # Mostra angulo no cotovelo
        ang = ref.get('ang_medio', 0)
        cv2.putText(frame, f"{int(ang)}°",
                    (pontos['cotovelo_dir'][0] + 12, pontos['cotovelo_dir'][1]),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COR_LINHA_REF, 2)


# ==========================================================
# AGACHAMENTO (Squat)
# Logica: angulo quadril-joelho-tornozelo. Pequeno = agachado, grande = de pe.
# ==========================================================
class Agachamento:
    nome = "Agachamento"
    descricao = "Agache mantendo as costas retas. Joelhos flexionam ate ~90 graus"

    @staticmethod
    def landmarks_usados():
        # Quadril 23/24, Joelho 25/26, Tornozelo 27/28
        return (23, 24, 25, 26, 27, 28)

    @staticmethod
    def extrair_pontos(marcos, w, h):
        return {
            'quadril_esq':   [int(marcos[23].x * w), int(marcos[23].y * h)],
            'quadril_dir':   [int(marcos[24].x * w), int(marcos[24].y * h)],
            'joelho_esq':    [int(marcos[25].x * w), int(marcos[25].y * h)],
            'joelho_dir':    [int(marcos[26].x * w), int(marcos[26].y * h)],
            'tornozelo_esq': [int(marcos[27].x * w), int(marcos[27].y * h)],
            'tornozelo_dir': [int(marcos[28].x * w), int(marcos[28].y * h)],
        }

    @staticmethod
    def calcular_metrica(pontos):
        ang_esq = RoscaDireta._angulo(
            pontos['quadril_esq'], pontos['joelho_esq'], pontos['tornozelo_esq']
        )
        ang_dir = RoscaDireta._angulo(
            pontos['quadril_dir'], pontos['joelho_dir'], pontos['tornozelo_dir']
        )
        ang_medio = (ang_esq + ang_dir) / 2
        # Agachado ~80-110, De pe ~160-180
        # metrica = angulo - 135 (ponto medio aproximado)
        metrica = ang_medio - 135
        return metrica, ang_esq - 135, ang_dir - 135, {'ang_medio': ang_medio}

    @staticmethod
    def fase_acima(metrica, margem_acima):
        # "acima" no nosso protocolo = agachado (angulo pequeno) -> metrica < -margem
        return metrica < -margem_acima * 1.5

    @staticmethod
    def fase_abaixo(metrica, margem_abaixo):
        # "abaixo" = de pe (angulo grande) -> metrica > +margem
        return metrica > margem_abaixo * 1.5

    @staticmethod
    def desenhar(frame, pontos, ref):
        cv2.line(frame, tuple(pontos['quadril_esq']), tuple(pontos['joelho_esq']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['joelho_esq']), tuple(pontos['tornozelo_esq']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['quadril_dir']), tuple(pontos['joelho_dir']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['joelho_dir']), tuple(pontos['tornozelo_dir']), COR_ESQUELETO, 2)
        cv2.line(frame, tuple(pontos['quadril_esq']), tuple(pontos['quadril_dir']), COR_ESQUELETO, 2)

        for p in [pontos['quadril_esq'], pontos['quadril_dir']]:
            cv2.circle(frame, tuple(p), 7, COR_JOINT_PRINCIPAL, -1)
        for p in [pontos['joelho_esq'], pontos['joelho_dir']]:
            cv2.circle(frame, tuple(p), 7, COR_JOINT_PIVO, -1)
        for p in [pontos['tornozelo_esq'], pontos['tornozelo_dir']]:
            cv2.circle(frame, tuple(p), 5, COR_JOINT_SEC, -1)

        ang = ref.get('ang_medio', 0)
        cv2.putText(frame, f"{int(ang)}°",
                    (pontos['joelho_dir'][0] + 12, pontos['joelho_dir'][1]),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COR_LINHA_REF, 2)


# ==========================================================
# REGISTRY
# ==========================================================
EXERCICIOS = {
    "Desenvolvimento Ombro": DesenvolvimentoOmbro,
    "Rosca Direta": RoscaDireta,
    "Agachamento": Agachamento,
    # Elevacao Lateral pode ser adicionada depois - similar a Desenvolvimento mas com angulo
}


def obter(nome_exercicio):
    """Retorna a classe do exercicio. Default: DesenvolvimentoOmbro."""
    return EXERCICIOS.get(nome_exercicio, DesenvolvimentoOmbro)
