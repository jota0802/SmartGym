# 🔧 Guia Completo de Montagem - Smart Gym

Guia passo-a-passo para montar o hardware fisico e rodar o sistema.

---

## 📦 1. O que voce precisa

### Hardware

| # | Componente | Quantidade | Observacao |
|---|---|---|---|
| 1 | **Arduino UNO** (ou Nano/Mega) | 1 | Microcontrolador principal |
| 2 | **Modulo MFRC522** (leitor RFID) | 1 | Le os cartoes/tags |
| 3 | **Cartao / Tag RFID** 13.56MHz | 1 ou mais | Frequencia NFC |
| 4 | **Jumpers femea-macho** (Dupont) | 7 | Para conectar Arduino ao MFRC522 |
| 5 | **Cabo USB tipo B** | 1 | Liga o Arduino ao computador |
| 6 | **Webcam** | 1 | Geralmente embutida no notebook |
| 7 | Protoboard (opcional) | 1 | Para organizar fios |

### Software

- **Arduino IDE** (gratis em arduino.cc)
- **Python 3.10+** instalado
- Biblioteca **MFRC522** (instalada via Arduino IDE)
- Dependencias Python (`requirements.txt` do projeto)

---

## 🧩 2. Conhecendo os componentes

### Arduino UNO

Microcontrolador que vai ler o cartao via SPI e enviar o UID pelo USB para o computador.

```
Arduino UNO (vista de cima):
                ┌────────────────────────┐
                │  □□□□□□□□□□□□□□□□□□    │ ← Pinos digitais 0-13
                │                        │
                │   ┌─────────┐          │
                │   │ ATmega  │          │
                │   └─────────┘          │
                │                        │
                │  □□□□□□    □□□□□□      │ ← Pinos analogicos / Power
                └────────────────────────┘
                       │
                    USB (B)
```

Pinos importantes que usaremos:
- **3.3V** (na fileira POWER)
- **GND** (qualquer um, tem varios)
- **D9** a **D13** (digital)

### Modulo MFRC522 (Leitor RFID)

Le cartoes de proximidade na frequencia 13.56MHz (mesma do NFC do celular).

```
Modulo MFRC522 (vista frontal):
   ┌──────────────────────────┐
   │  ⌗ SDA  3.3V             │
   │  ⌗ SCK  RST              │
   │  ⌗ MOSI GND              │   ← 8 pinos numa fileira
   │  ⌗ MISO IRQ              │     (ou 2 colunas de 4)
   │                          │
   │       ╔═══════╗          │
   │       ║ Bobina║          │   ← Antena do leitor
   │       ║       ║          │
   │       ╚═══════╝          │
   └──────────────────────────┘
```

> **Importante:** A ordem dos pinos varia entre fabricantes. Sempre confira a serigrafia (texto pequeno) ao lado de cada pino.

### Cartao / Tag RFID

Pode ser:
- **Cartao branco** estilo cartao de banco
- **Tag chaveiro** (chaveirinho azul)

Ambos tem um **UID unico** que o leitor vai capturar.

---

## ⚠️ 3. Aviso CRITICO antes de comecar

### NUNCA conecte o MFRC522 em 5V

O modulo MFRC522 opera em **3.3V**. Se voce alimentar em 5V, ele queima na hora (literalmente solta fumaca em alguns casos).

```
✅ CORRETO:   Pino "3.3V" do MFRC522  →  Pino "3.3V" do Arduino
❌ ERRADO:    Pino "3.3V" do MFRC522  →  Pino "5V" do Arduino  ← QUEIMA!
```

Confira **duas vezes** essa conexao antes de plugar o USB.

---

## 🔌 4. Mapeamento das conexoes

| Pino MFRC522 | Pino Arduino UNO | Funcao | Cor sugerida do jumper |
|---|---|---|---|
| **3.3V** | **3.3V** | Alimentacao | Vermelho |
| **GND** | **GND** | Terra | Preto |
| **RST** | **D9** | Reset | Amarelo |
| **SDA / SS** | **D10** | Slave Select SPI | Verde |
| **MOSI** | **D11** | SPI - dados saida | Azul |
| **MISO** | **D12** | SPI - dados entrada | Branco |
| **SCK** | **D13** | SPI - clock | Laranja |
| **IRQ** | (nao conecta) | Interrupcao - nao usado | - |

> Cores sao apenas sugestao para facilitar a identificacao. Nao tem efeito eletrico.

---

## 🛠 5. Montagem passo-a-passo

### Etapa 1: Preparacao

1. **Desligue tudo.** Tire o cabo USB do Arduino se estiver plugado.
2. Coloque Arduino e MFRC522 em uma superficie nao-condutiva (mesa de madeira, tapete antiestatico).
3. Separe os 7 jumpers femea-macho.

### Etapa 2: Alimentacao primeiro (3.3V + GND)

Sempre comece pela alimentacao para nao confundir.

1. Pegue um jumper (preferencialmente vermelho).
2. Encaixe a ponta femea no pino **3.3V** do MFRC522.
3. A outra ponta no pino **3.3V** do Arduino (NA FILEIRA "POWER", nao 5V!).

4. Pegue outro jumper (preferencialmente preto).
5. Encaixe a ponta femea no pino **GND** do MFRC522.
6. A outra ponta em qualquer **GND** do Arduino.

### Etapa 3: Pinos SPI

1. Jumper `SDA` (MFRC522) → pino `D10` (Arduino)
2. Jumper `MOSI` → pino `D11`
3. Jumper `MISO` → pino `D12`
4. Jumper `SCK` → pino `D13`

### Etapa 4: Reset

1. Jumper `RST` (MFRC522) → pino `D9` (Arduino)

### Etapa 5: Confira tudo

Antes de ligar, vai um por um:
- ✅ 3.3V do modulo esta no 3.3V do Arduino (NAO 5V)
- ✅ GND ↔ GND
- ✅ D9 ↔ RST
- ✅ D10 ↔ SDA (SS)
- ✅ D11 ↔ MOSI
- ✅ D12 ↔ MISO
- ✅ D13 ↔ SCK
- ✅ IRQ desconectado

### Etapa 6: Ligue o Arduino

Conecte o cabo USB no Arduino e no computador.

- **LED verde** no Arduino deve acender (alimentacao OK)
- **LED no MFRC522** (algumas placas tem) deve acender

Se algo nao acender ou esquentar, **desconecte imediatamente** e refaca as conexoes.

---

## 💻 6. Configurando o Arduino IDE

### Etapa 1: Instalar a Arduino IDE

Baixe em https://www.arduino.cc/en/software

### Etapa 2: Instalar a biblioteca MFRC522

1. Abra a Arduino IDE
2. Menu: **Sketch > Include Library > Manage Libraries**
3. Pesquise: `MFRC522`
4. Instale a biblioteca **"MFRC522"** de **Miguel Balboa** (a mais popular)

### Etapa 3: Abrir o sketch do projeto

1. **File > Open**
2. Navegue ate `CP-IOT/Arduino/SmartGym_RFID/SmartGym_RFID.ino`
3. Abra o arquivo

### Etapa 4: Selecionar placa e porta

1. **Tools > Board > Arduino AVR Boards > Arduino Uno**
2. **Tools > Port** → selecione a porta do Arduino:
   - **macOS:** algo como `/dev/cu.usbmodem14101`
   - **Windows:** `COM3`, `COM5`, etc
   - **Linux:** `/dev/ttyACM0` ou `/dev/ttyUSB0`

### Etapa 5: Upload do codigo

1. Clique no botao **➡ Upload** (icone de seta para direita)
2. Aguarde alguns segundos
3. Deve aparecer **"Done uploading"** no terminal de baixo

Se der erro de compilacao, geralmente e:
- Biblioteca MFRC522 nao instalada (volte na Etapa 2)
- Placa errada selecionada
- Porta errada

---

## 🧪 7. Testando o leitor

### Teste isolado (apenas Arduino + Serial Monitor)

1. Na Arduino IDE: **Tools > Serial Monitor**
2. No canto inferior direito, selecione **9600 baud**
3. Deve aparecer a mensagem inicial: `Smart Gym - Aproxime seu cartao...`
4. **Aproxime o cartao RFID** do modulo (encoste perto da bobina)
5. Deve aparecer o UID: algo como `F9:39:53:73`

> Se nada acontecer ao aproximar, veja a secao **Problemas Comuns** no final.

### Anotando o UID do seu cartao

**IMPORTANTE:** Anote o UID que apareceu. Voce vai precisar dele para cadastrar no banco.

```
Meu cartao: F9:39:53:73   ← exemplo
```

---

## 🐍 8. Configurando o Python

### Etapa 1: Instalar Python (se ainda nao tem)

**macOS** (recomendado via Homebrew):
```bash
brew install python@3.12
brew install python-tk@3.12
```

**Windows / Linux:** Baixe em python.org (3.10 ou superior).

### Etapa 2: Criar ambiente virtual

Na pasta do projeto:

```bash
cd CP-IOT/PythonProject
python3 -m venv .venv312
source .venv312/bin/activate     # macOS/Linux
# ou
.venv312\Scripts\activate         # Windows
```

### Etapa 3: Instalar dependencias

```bash
pip install -r requirements.txt
```

Isso instala: opencv-python, mediapipe, numpy, pyserial, matplotlib.

### Etapa 4: Inicializar o banco de dados

```bash
python3 cadastrar_alunos.py
```

Isso cria o arquivo `smart_gym.db` com os alunos da equipe ja cadastrados.

### Etapa 5: Cadastrar seu cartao no banco

Pegue o UID que voce anotou e adicione ao banco. Voce tem duas opcoes:

**Opcao A — Pela interface (mais facil):**
1. Rode o app: `python3 cp2_main.py`
2. Clique no botao **"+ Cadastrar"** no topo
3. Clique em **"Ler RFID"** e aproxime o cartao
4. Preencha o nome, exercicio e objetivo
5. Clique em **"Cadastrar"**

**Opcao B — Editando o script:**

Edite `cadastrar_alunos.py` e adicione uma linha:

```python
ALUNOS_INICIAIS = [
    ...
    ("SEU:UID:AQUI", "Seu Nome", "Desenvolvimento Ombro", 8),
]
```

Depois rode: `python3 cadastrar_alunos.py`

---

## ▶️ 9. Rodando o sistema completo

### Antes de rodar

**⚠️ FECHE O SERIAL MONITOR DA ARDUINO IDE!** A porta serial nao pode ser compartilhada entre o Arduino IDE e o Python. Se o Serial Monitor estiver aberto, o Python nao consegue ler o RFID.

### Iniciando o app

```bash
cd CP-IOT/PythonProject
.venv312/bin/python cp2_main.py
```

Devem abrir **duas janelas**:

1. **Painel Smart Gym** (Tkinter) - status, dados do aluno, contador, historico
2. **Janela da Camera** (OpenCV) - video da webcam com esqueleto

### Fluxo de uso

1. **Tela inicial:** Status "AGUARDANDO LOGIN"
2. **Aproxime o cartao** RFID do modulo MFRC522
3. Sistema reconhece, faz login automatico, **toca o som de boas-vindas**
4. Status muda para "TREINO ATIVO" (verde)
5. **Execute o exercicio** (desenvolvimento de ombro): bracos sobem acima da linha dos ombros e voltam
6. A cada repeticao, o sistema **conta automaticamente** e toca um beep
7. Ao atingir o objetivo:
   - Toca som de sucesso
   - Voz anuncia "Treino concluido"
   - Mostra o **resumo** (tempo, cadencia, simetria)
   - Inicia **descanso adaptativo** (60s ou 90s baseado na velocidade)
8. Apos o descanso, volta a tela de espera

### Modo convidado (sem RFID)

Se nao tiver Arduino conectado, ainda da pra usar:
- Aperte **`S`** na janela da camera, ou
- Clique no botao "▶ Entrar como Convidado"

### Bypass / atalhos

Durante a demo, voce pode usar atalhos pra acelerar:
- `[+]` na camera = adiciona uma rep manual (sem precisar fazer o exercicio)
- `[P]` = pula descanso ou conclui treino
- `[R]` = reseta para tela inicial
- `[Q]` = encerra o programa

---

## 🐛 10. Problemas comuns

### "Arduino OFF" no terminal do Python

**Causa:** Serial Monitor da Arduino IDE esta aberto, segurando a porta.

**Solucao:** Feche o Serial Monitor (icone de lupa no canto superior direito da Arduino IDE).

Se o problema persistir, verifique se nao tem outro Arduino IDE ou processo Python rodando:

```bash
lsof /dev/cu.usbmodem*
```

E mate o processo que aparecer.

---

### Leitor nao detecta cartao

**Sintomas:** Serial Monitor mostra "Aproxime seu cartao" mas nao reconhece quando aproxima.

**Causas e solucoes:**

1. **Cartao incompativel:** Use cartao **13.56MHz** (NFC). Cartoes de 125kHz nao funcionam neste modulo.

2. **Cartao muito longe:** Encoste o cartao **bem proximo** da bobina (a parte espiral do modulo). Geralmente ate 3 cm.

3. **Conexoes ruins:** Verifique se os jumpers estao bem encaixados. Mexa levemente em cada um.

4. **Modulo defeituoso:** Se nada funcionar, o modulo pode estar com defeito de fabrica.

---

### Modulo MFRC522 esquenta muito

**Causa:** Provavelmente foi ligado em 5V (queimou).

**Solucao:** Desligue imediatamente. Modulo queimado precisa ser substituido.

---

### Cartao detecta mas o app diz "UID nao cadastrado"

**Causa:** O UID do cartao nao esta no banco de dados.

**Solucao:**
- Use o botao **"+ Cadastrar"** no app e clique em **"Ler RFID"** para auto-preencher
- Ou edite `cadastrar_alunos.py` adicionando o UID e rode o script

---

### Webcam nao abre / camera preta

**Causa:** Outra aplicacao esta usando a webcam (Zoom, Teams, FaceTime).

**Solucao:** Feche outras aplicacoes que usam camera. No macOS, pode ser necessario dar permissao em **System Settings > Privacy & Security > Camera**.

---

### Pose nao e detectada

**Sintomas:** App rodando, mas nao desenha o esqueleto.

**Causas e solucoes:**

1. **Iluminacao ruim:** Fique em local bem iluminado.
2. **Distancia errada:** Fique a uns 1.5-2 metros da camera.
3. **Roupa parecida com o fundo:** Use roupa contrastante.
4. **Camera com lente suja:** Limpe a lente.

---

### Reps nao sao contadas

**Causa:** O movimento nao esta cruzando a linha dos ombros completamente.

**Solucao:**
1. Va em **Config** no painel
2. Diminua o valor de **Margem ACIMA** (ex: de 20 para 10 pixels)
3. Salve

Ou faca o movimento de forma mais ampla — levante os cotovelos bem acima dos ombros.

---

## 📁 11. Estrutura final dos arquivos

Depois de tudo configurado, sua pasta deve estar assim:

```
CP-IOT/
├── Arduino/
│   ├── SmartGym_RFID/
│   │   └── SmartGym_RFID.ino       ← upload este para o Arduino
│   └── SmartGym_Botoes/
│       └── SmartGym_Botoes.ino     ← alternativa sem RFID (usa botoes)
├── PythonProject/
│   ├── cp2_main.py                 ← rode este para abrir o app
│   ├── cadastrar_alunos.py         ← rode antes da 1a vez (seed do banco)
│   ├── database.py
│   ├── exercicios.py
│   ├── settings.py
│   ├── cadastro_ui.py
│   ├── grafico_historico.py
│   ├── exportar.py
│   ├── ui_helpers.py
│   ├── smart_gym.db                ← gerado pelo seed
│   ├── settings.json               ← gerado ao abrir Config
│   ├── pose_landmarker_full.task
│   └── requirements.txt
├── README.md
└── MONTAGEM.md                     ← este arquivo
```

---

## ⚡ 12. Checklist rapido pra demonstracao

Antes de comecar a apresentacao:

- [ ] Arduino plugado no USB do computador
- [ ] MFRC522 com 7 jumpers conectados (e 3.3V conferido!)
- [ ] LED do Arduino aceso
- [ ] Cartao RFID em maos
- [ ] Arduino IDE FECHADA (Serial Monitor fechado)
- [ ] Webcam liberada (Zoom/Teams fechado)
- [ ] Banco de dados populado (`python3 cadastrar_alunos.py` rodado pelo menos uma vez)
- [ ] App rodando: `.venv312/bin/python cp2_main.py`
- [ ] Painel Tkinter abriu sem erro
- [ ] Janela da camera abriu mostrando voce

Se tudo isso esta OK, basta aproximar o cartao e fazer a demo!

---

## 🆘 Em caso de duvida

Re-leia este guia do inicio, especialmente:
- Secao 3 (aviso 3.3V)
- Secao 4 (mapeamento de pinos)
- Secao 10 (problemas comuns)

Boa demo! 🚀
