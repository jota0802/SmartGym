# Smart Gym

> Estação inteligente de treino com identificação RFID, contagem automática de repetições por visão computacional, persistência em SQLite e interface gráfica em Tkinter.

![Smart Gym - Setup com Arduino e RFID](docs/images/hero-setup.jpg)

---

## Equipe (3ESPZ)

| Nome | RM |
| --- | --- |
| Lucca Borges | 554608 |
| Ruan Melo | 557599 |
| Rodrigo Jimenez | 558148 |
| João Victor Franco | 556790 |

---

## Demonstração em vídeo

[![Assistir demonstração](docs/images/app-cadastro.jpg)](docs/demo.mp4)

> Clique na imagem acima para baixar/assistir o vídeo (`docs/demo.mp4` — 68 MB, 2:35min).

O vídeo mostra o fluxo completo:
1. Aproximação do cartão RFID no leitor MFRC522
2. Identificação automática do aluno na interface
3. Câmera ativa com detecção de esqueleto via MediaPipe
4. Contagem de repetições em tempo real
5. Registro do log no banco SQLite
6. Cadastro de novo aluno via UI com leitura automática do cartão

---

## O Projeto

Sistema desenvolvido como Checkpoint 02 da disciplina **Physical Computing (IOT & IOB)** da FIAP, sob orientação do Prof. Lucas D. Augusto. Evolução natural do CP01 (que já implementava captura biométrica + identificação RFID), agora adicionando **persistência de dados** e **interface homem-máquina (IHM)** completa.

### Stack

| Camada | Tecnologia |
| --- | --- |
| Hardware | Arduino UNO + Módulo RFID MFRC522 + Webcam |
| Microcontrolador | C++ (Arduino IDE) com bibliotecas SPI + MFRC522 |
| Comunicação | UART Serial 9600 baud |
| Visão Computacional | MediaPipe Pose Landmarker (Google) |
| Interface Gráfica | Tkinter (painel) + OpenCV (câmera) |
| Banco de Dados | SQLite 3 (embutido) |
| Audio | macOS `afplay` + `say` (TTS) |
| Linguagem | Python 3.10+ |

### Demonstração de tela

![App em treino ativo](docs/images/app-treino-ativo.jpg)

O painel mostra (da esquerda para direita): câmera com esqueleto detectado, toolbar de ações (Cadastrar / Histórico / Exportar / Config), status "TREINO ATIVO", botões contextuais de bypass, dados do aluno identificado, contador grande de repetições com barra de progresso amarela, métricas em tempo real (TEMPO / CADÊNCIA / SIMETRIA) e histórico de acessos.

---

## Como funciona

### Arquitetura

```text
┌──────────────┐     Serial USB      ┌──────────────────────────────┐
│  Arduino UNO │ ──────────────────> │  Python (cp2_main.py)        │
│  + MFRC522   │   UID do cartão     │                              │
│  (RFID)      │   ex: F9:39:53:73   │  ┌────────────────────────┐  │
└──────────────┘                     │  │  Tkinter (IHM)         │  │
                                     │  │  - Status / Identidade │  │
         ┌───────────┐               │  │  - Contador / Cadência │  │
         │  Webcam   │ ────────────> │  │  - Histórico (DB)      │  │
         └───────────┘   Video       │  └────────────────────────┘  │
                                     │  ┌────────────────────────┐  │
                                     │  │  OpenCV + MediaPipe    │  │
                                     │  │  - Esqueleto + tracking│  │
                                     │  └────────────────────────┘  │
                                     │  ┌────────────────────────┐  │
                                     │  │  SQLite (smart_gym.db) │  │
                                     │  │  - alunos / log        │  │
                                     │  └────────────────────────┘  │
                                     └──────────────────────────────┘
```

### Lógica do exercício (Desenvolvimento de Ombro)

Diferente do approach tradicional por ângulos, este projeto mede a **posição vertical dos cotovelos em relação à linha dos ombros**:

1. Sistema traça a linha horizontal média dos ombros (landmarks 11 e 12 do MediaPipe)
2. Rastreia a posição Y dos cotovelos (landmarks 13 e 14) com suavização temporal (média móvel de 8 frames)
3. Quando ambos os cotovelos passam acima da linha do ombro (margem -20px) → fase "ACIMA"
4. Quando voltam abaixo (margem +20px) → fase "ABAIXO" + 1 repetição contada
5. Margens evitam contagem dupla por jitter dos landmarks

### Sistema adaptativo

- **Cadência**: tempo médio por repetição calculado em tempo real
- **Score de simetria** (0-100): penaliza diferença entre cotovelos no pico de cada rep
- **Descanso adaptativo**:
  - Treino < 35s → sugere 90s de descanso (ritmo rápido detectado)
  - Treino ≥ 35s → sugere 60s de descanso (ritmo controlado)
  - Limites configuráveis no painel **Configurações**

### Audio feedback

| Evento | Som |
| --- | --- |
| Login bem-sucedido | Voz TTS: "Bem-vindo, [Nome]. Iniciando [Exercício]." |
| Cada repetição contada | Beep `Tink.aiff` |
| Treino concluído | Som `Glass.aiff` + voz: "Treino concluído. X repetições." |
| Fim do descanso | Som `Hero.aiff` + voz: "Descanso concluído." |

---

## Banco de Dados (SQLite)

Arquivo `PythonProject/smart_gym.db` (gerado automaticamente ao rodar `cadastrar_alunos.py`).

### Tabela `alunos`

Cadastro dos atletas autorizados.

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Identificador interno |
| `uid_rfid` | TEXT UNIQUE NOT NULL | UID do cartão (ex: `F9:39:53:73`) |
| `nome` | TEXT NOT NULL | Nome completo |
| `exercicio` | TEXT NOT NULL | Exercício designado |
| `objetivo_reps` | INTEGER NOT NULL | Meta de repetições |

### Tabela `acessos_log`

Histórico completo de treinos com métricas detalhadas.

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Identificador do registro |
| `aluno_id` | INTEGER (FK → alunos.id) | Referência ao aluno |
| `timestamp` | TEXT NOT NULL | Data/hora do acesso (`YYYY-MM-DD HH:MM:SS`) |
| `reps_realizadas` | INTEGER | Repetições efetivas |
| `duracao_segundos` | REAL | Tempo total do treino |
| `tempo_medio_rep` | REAL | Cadência (s/rep) |
| `score_simetria` | REAL | Qualidade da postura (0-100) |

---

## Hardware

### Componentes

| Componente | Quantidade | Função |
| --- | --- | --- |
| Arduino UNO | 1 | Leitura RFID e comunicação serial |
| Módulo RFID MFRC522 | 1 | Leitor do cartão |
| Cartão/Tag RFID 13.56MHz | 1+ | Identificação |
| Webcam | 1 | Captura para detecção de pose |
| Jumpers macho-fêmea | 7 | Conexões SPI |
| Cabo USB tipo B | 1 | Arduino ↔ Computador |

### Diagrama de conexão

```text
MFRC522          Arduino UNO
────────         ───────────
SDA (SS)  ────>  Pino 10
SCK       ────>  Pino 13
MOSI      ────>  Pino 11
MISO      ────>  Pino 12
IRQ       ────>  (não conectado)
GND       ────>  GND
RST       ────>  Pino 9
3.3V      ────>  3.3V   ⚠️ NUNCA use 5V — queima o módulo!
```

Para o guia completo de montagem física passo-a-passo, consulte **[MONTAGEM.md](MONTAGEM.md)**.

---

## Instalação e uso

### Pré-requisitos

- Python 3.10+ (recomendado 3.12 via Homebrew no macOS)
- Arduino IDE (apenas se for usar RFID real)
- Webcam

### Passo a passo

```bash
# 1. Clonar o repositório
git clone <url-do-repo>
cd SmartGym/PythonProject

# 2. Criar ambiente virtual
python3 -m venv .venv
source .venv/bin/activate         # macOS/Linux
# .venv\Scripts\activate          # Windows

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Popular o banco com alunos iniciais
python cadastrar_alunos.py

# 5. (Opcional) Compilar e enviar o sketch Arduino
#    Abra Arduino/SmartGym_RFID/SmartGym_RFID.ino na Arduino IDE
#    Instale a biblioteca "MFRC522" (Miguel Balboa) via Library Manager
#    Faça upload para o Arduino
#    Feche o Serial Monitor antes de seguir!

# 6. Rodar o aplicativo
python cp2_main.py
```

Vão abrir duas janelas:
- **Painel Smart Gym** (Tkinter): status, identificação, contador, histórico
- **Câmera** (OpenCV): vídeo com esqueleto sobreposto

### Sem Arduino?

Pressione **`S`** na janela da câmera ou clique no botão "▶ Entrar como Convidado" para usar o modo demo (sem RFID).

---

## Controles e atalhos

### Painel (Tkinter)

| Botão | Função |
| --- | --- |
| **+ Cadastrar** | Modal de cadastro de aluno (com leitura automática de RFID) |
| **Histórico** | Janela com gráficos das últimas sessões |
| **Exportar CSV** | Salva todo o histórico em CSV na pasta do projeto |
| **Configurações** | Sliders para ajustar sensibilidade, descanso e áudio |
| **−** / **+** (ao lado da meta) | Ajusta o objetivo de repetições do treino atual |
| **▶ Entrar como Convidado** | Login sem RFID (modo demo) |
| **+1 Rep** (bypass) | Adiciona 1 rep manualmente |
| **Concluir** (bypass) | Força conclusão do treino atual |
| **Cancelar** (bypass) | Cancela treino sem salvar conclusão |
| **⏭ Pular Descanso** | Pula o timer de descanso |

### Janela da câmera

| Tecla | Função |
| --- | --- |
| `S` | Login como convidado (na tela inicial) |
| `+` ou `=` | Adicionar rep manual (bypass) |
| `P` | Pular (conclui treino ou descanso) |
| `R` | Reset/Cancelar |
| `Q` | Encerrar o programa |

Os atalhos aparecem dinamicamente no rodapé da janela da câmera conforme o estado atual.

---

## Multi-exercício

O sistema suporta diferentes exercícios. Cada aluno tem seu exercício no cadastro, e a lógica de contagem se adapta:

| Exercício | Métrica | Landmarks | Lógica |
| --- | --- | --- | --- |
| **Desenvolvimento Ombro** | Posição Y do cotovelo | 11-16 | Cotovelos sobem acima da linha do ombro |
| **Rosca Direta** | Ângulo ombro-cotovelo-pulso | 11-16 | Flexão/extensão do braço |
| **Agachamento** | Ângulo quadril-joelho-tornozelo | 23-28 | Flexão das pernas |

Cada exercício é implementado como uma classe em `exercicios.py` seguindo a mesma interface.

---

## Estrutura do projeto

```text
SmartGym/
├── PythonProject/
│   ├── cp2_main.py              # App principal (entrada)
│   ├── database.py              # Acesso ao SQLite
│   ├── exercicios.py            # Lógica de cada exercício
│   ├── settings.py              # Painel de configurações
│   ├── cadastro_ui.py           # Modal de cadastro
│   ├── grafico_historico.py     # Janela com gráficos
│   ├── exportar.py              # Export CSV
│   ├── ui_helpers.py            # Componentes UI compartilhados
│   ├── cadastrar_alunos.py      # Script de seed do banco
│   ├── Aula_6.py                # Versão CP1 (apenas OpenCV)
│   ├── requirements.txt
│   └── pose_landmarker_full.task  # Modelo MediaPipe (9 MB)
├── Arduino/
│   ├── SmartGym_RFID/
│   │   └── SmartGym_RFID.ino    # Sketch com MFRC522
│   └── SmartGym_Botoes/
│       └── SmartGym_Botoes.ino  # Alternativa sem RFID
├── docs/
│   ├── demo.mp4                 # Vídeo de demonstração (68 MB)
│   └── images/                  # Screenshots
├── MONTAGEM.md                  # Guia de montagem física
└── README.md                    # Este arquivo
```

---

## Bibliotecas

### Python (`requirements.txt`)

| Biblioteca | Função |
| --- | --- |
| `opencv-python` | Captura de vídeo e renderização |
| `mediapipe` | Detecção de pose corporal |
| `numpy` | Cálculos numéricos |
| `pyserial` | Comunicação UART com Arduino |
| `matplotlib` | Gráfico de histórico embedado no Tkinter |

> `sqlite3` e `tkinter` são embutidos no Python.

### Arduino

| Biblioteca | Instalação | Função |
| --- | --- | --- |
| `SPI.h` | Embutida na Arduino IDE | Protocolo SPI |
| `MFRC522` | Library Manager (Miguel Balboa) | Controle do leitor RFID |

---

## Diferenciais técnicos

- **Suavização temporal** dos landmarks (média móvel de 8 frames) — esqueleto não treme mesmo com webcam de baixa qualidade
- **Score de qualidade de postura** baseado em simetria dos pontos no pico de cada repetição
- **Descanso adaptativo** baseado em cadência (atende ao requisito do PDF do professor sobre fadiga muscular)
- **Detecção automática de porta serial** em macOS / Linux / Windows — não precisa configurar
- **Botões customizados** (Frame + Label) — cores funcionam consistentemente em qualquer plataforma, mesmo no macOS onde `tk.Button` ignora `bg`
- **Multi-exercício extensível** — basta adicionar uma classe em `exercicios.py`
- **Migração segura de schema** do banco — colunas novas são adicionadas com `ALTER TABLE` sem perder dados existentes

---

## Documentação adicional

- **[MONTAGEM.md](MONTAGEM.md)** — Guia completo passo-a-passo para montar o hardware físico (componentes, diagrama, troubleshooting)
- **[docs/demo.mp4](docs/demo.mp4)** — Vídeo de demonstração

---

## Licença

Projeto acadêmico para a disciplina Physical Computing (IOT & IOB) — FIAP 2026.
