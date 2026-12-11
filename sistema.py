import ctypes
from ctypes import wintypes
import json
import logging
import re
import sys
import threading
import time
from collections import deque
from difflib import SequenceMatcher
from pathlib import Path

ARTE = r""" __    __   ______   ________  ______  ________  __      __        __    __   ______   _______    ______   __    __   ______   __    __ 
/  \  /  | /      \ /        |/      |/        |/  \    /  |      /  |  /  | /      \ /       \  /      \ /  |  /  | /      \ /  \  /  |
$$  \ $$ |/$$$$$$  |$$$$$$$$/ $$$$$$/ $$$$$$$$/ $$  \  /$$/       $$ | /$$/ /$$$$$$  |$$$$$$$  |/$$$$$$  |$$ |  $$ |/$$$$$$  |$$  \ $$ |
$$$  \$$ |$$ |  $$ |   $$ |     $$ |  $$ |__     $$  \/$$/        $$ |/$$/  $$ |__$$ |$$ |__$$ |$$ |__$$ |$$ |  $$ |$$ \__$$/ $$$  \$$ |
$$$$  $$ |$$ |  $$ |   $$ |     $$ |  $$    |     $$  $$/         $$  $$<   $$    $$ |$$    $$< $$    $$ |$$ |  $$ |$$      \ $$$$  $$ |
$$ $$ $$ |$$ |  $$ |   $$ |     $$ |  $$$$$/       $$$$/          $$$$$  \  $$$$$$$$ |$$$$$$$  |$$$$$$$$ |$$ |  $$ | $$$$$$  |$$ $$ $$ |
$$ |$$$$ |$$ \__$$ |   $$ |    _$$ |_ $$ |          $$ |          $$ |$$  \ $$ |  $$ |$$ |  $$ |$$ |  $$ |$$ \__$$ |/  \__$$ |$$ |$$$$ |
$$ | $$$ |$$    $$/    $$ |   / $$   |$$ |          $$ |          $$ | $$  |$$ |  $$ |$$ |  $$ |$$ |  $$ |$$    $$/ $$    $$/ $$ | $$$ |
$$/   $$/  $$$$$$/     $$/    $$$$$$/ $$/           $$/           $$/   $$/ $$/   $$/ $$/   $$/ $$/   $$/  $$$$$$/   $$$$$$/  $$/   $$/ """

RESET, NEG, CINZA, VERMELHO, VERDE, AMARELO, CIANO = (f"\x1b[{c}m" for c in (0, 1, 90, 91, 92, 93, 96))


def cabecalho():
    if sys.platform == "win32":
        k = ctypes.windll.kernel32
        saida = k.GetStdHandle(-11)
        k.SetConsoleTitleW("Monitor - sistema.py")
        k.SetConsoleMode(saida, 7)
        largura = max(map(len, ARTE.splitlines())) + 2
        k.SetConsoleScreenBufferSize(saida, wintypes._COORD(largura, 3000))
        janela = wintypes.SMALL_RECT(0, 0, largura - 1, 34)
        k.SetConsoleWindowInfo(saida, True, ctypes.byref(janela))
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\x1b[2J\x1b[H", end="")
    for cor, linha in zip((94, 94, 94, 94, 94, 34, 34, 35, 35), ARTE.splitlines()):
        print(re.sub(r"\$+", lambda m: f"\x1b[{cor}m{m[0]}\x1b[97m", "\x1b[97m" + linha))
    print(RESET)


def painel(itens):
    print(CINZA + "─" * 70)
    for nome, valor in itens:
        print(f" {CINZA}{nome:<12}{RESET}{valor}")
    print(CINZA + "─" * 70 + RESET)


def log(simbolo, cor, texto):
    print(f"\r\x1b[2K {CINZA}{time.strftime('%H:%M:%S')}{RESET}  {cor}{simbolo} {texto}{RESET}")


def status(cor, texto):
    print(f"\r\x1b[2K {cor}● {texto}{RESET}", end="", flush=True)


cabecalho()
if "--banner" in sys.argv:
    sys.exit()

import cv2
import mss
import numpy as np
import onnxruntime
import requests
from rapidocr import RapidOCR


CONGELADO = getattr(sys, "frozen", False)
PASTA = Path(sys.executable if CONGELADO else __file__).resolve().parent
ARQUIVO_CONFIG = PASTA / "config.json"

def sair(mensagem):
    log("✖", VERMELHO, mensagem)
    input("Pressione Enter para sair...")
    sys.exit(1)


def carregar_config():
    if not ARQUIVO_CONFIG.exists():
        sair(f"Arquivo não encontrado: {ARQUIVO_CONFIG}")

    try:
        config = json.loads(ARQUIVO_CONFIG.read_text(encoding="utf-8-sig"))
        webhook = config["webhook_url"].strip()
        avisar = config["avisar"]

        for nome, valor in avisar.items():
            if nome not in VARIACOES or not isinstance(valor, bool):
                sair(f"Opção inválida no config.json: {nome}. Confira o nome e use true ou false.")
    except json.JSONDecodeError as erro:
        sair(f"Erro no config.json (linha {erro.lineno}). Use true/false em minúsculo e confira vírgulas e aspas.")
    except (KeyError, TypeError, AttributeError):
        sair("O config.json precisa ter os campos 'webhook_url' e 'avisar'.")

    if not webhook.startswith("https://"):
        sair("Coloque sua webhook no campo 'webhook_url' do config.json.")

    return webhook, avisar


VARIACOES = {
    "Common": ["common"],
    "Rare": ["rare"],
    "Epic": ["epic"],
    "Legendary": ["legendary", "lendary"],
    "Mythical": ["mythical", "mythic"],
    "Secret": ["secret", "segredo", "secreto"],
}

WEBHOOK_URL, AVISAR = carregar_config()

MARCAR_EVERYONE = True
ENVIAR_PRINT = True
INTERVALO = 0
LARGURA_LEITURA = 960
ESPERA_MINIMA = 3
MONITOR = 1

AREA = (0.15, 0.15, 0.85, 0.90)
USAR_PLACA_DE_VIDEO = True

REALCE_ESCURO = (20, 50, 110)   # do preto mais escuro (vanta black) até cinza escuro/médio
RAZAO_PRETO_MIN = 0.000001      # permite realçar textos pretos que ocupam poucos pixels
ESPERA_REALCE = 0.5             # intervalo mínimo entre ciclos de realce
CONFIANCA_REALCE = 0.5

ESPERA_SECRET = 1               # intervalo mínimo entre dois avisos de Secret
ALCANCE_NOME = 2.5              # procura o nome do item até N alturas acima/abaixo da palavra Secret

JANELAS_IGNORADAS = [
    "discord",
    "cmd.exe",
    "prompt de comando",
    "powershell",
    "config.json",
    Path(__file__).name.lower(),
]

if CONGELADO:
    JANELAS_IGNORADAS.append(Path(sys.executable).name.lower())


def janela_da_frente():
    if sys.platform != "win32":
        return ""
    user32 = ctypes.windll.user32
    titulo = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(user32.GetForegroundWindow(), titulo, 256)
    return titulo.value.lower()


def combina(alvo, palavra):
    return alvo in palavra or (
        len(alvo) >= 6 and SequenceMatcher(None, alvo, palavra).ratio() >= 0.82
    )


def normalizar(texto):
    return re.sub(r"\?(?:\s*\?)+", lambda m: "?" * m[0].count("?"), texto.lower())


def contar_secret(textos):
    # Só vale o nome inteiro: "secure", "ecret", "decreto", "secretária" etc. não contam
    total = 0
    for texto in textos:
        separado = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", texto)  # "SecretPet" -> "Secret Pet"
        total += max(
            sum(p in VARIACOES["Secret"] for p in re.findall(r"[a-zà-ÿ]+", t.lower()))
            for t in (texto, separado)
        )
    return total


def contar(textos):
    palavras = re.findall(r"[a-z0-9]+|\?+", " ".join(normalizar(x) for x in textos))
    return {
        raridade: contar_secret(textos) if raridade == "Secret"
        else sum(any(combina(a, p) for a in VARIACOES[raridade]) for p in palavras)
        for raridade, ativa in AVISAR.items() if ativa
    }


def textos_do_secret(itens):
    # Textos escritos junto de cada "Secret" (nome do item); números são ignorados
    caixas = [(t, c[:, 0].min(), c[:, 1].min(), c[:, 0].max(), c[:, 1].max()) for t, c in itens]

    def letras(t):
        return "".join(p for p in re.findall(r"[a-zà-ÿ]+", t.lower()) if p not in VARIACOES["Secret"])

    achados = set()
    for texto, x0, y0, x1, y1 in caixas:
        if not contar_secret([texto]):
            continue
        if len(letras(texto)) > 20:  # frase inteira (chat/anúncio): ela mesma identifica
            achados.add(letras(texto))
            continue
        alcance = (y1 - y0) * ALCANCE_NOME
        for outro, a0, b0, a1, b1 in caixas:
            if a0 < x1 and a1 > x0 and b0 < y1 + alcance and b1 > y0 - alcance:
                achados.add(letras(outro))
    return {t for t in achados if len(t) >= 4}


def tem_parecido(texto, outros):
    # tolera pequenos erros de leitura e o nome lido em pedaços
    return any(texto in o or SequenceMatcher(None, texto, o).ratio() >= 0.75 for o in outros)


class NomesDoSecret:
    """Lembra os textos junto de "Secret" para perceber quando passou a ser outro item."""

    def __init__(self):
        self.conhecidos = {}  # texto -> leituras seguidas sem aparecer
        self.novos = set()
        self.atuais = set()

    def mudou(self, textos):
        for nome in list(self.conhecidos):
            self.conhecidos[nome] = 0 if tem_parecido(nome, textos) else self.conhecidos[nome] + 1
            if self.conhecidos[nome] >= 3:
                del self.conhecidos[nome]
        novos = {t for t in textos if not tem_parecido(t, self.conhecidos)}
        # só vale na 2ª leitura seguida, para um erro do OCR não gerar aviso
        confirmado = any(tem_parecido(t, self.novos) for t in novos)
        self.novos, self.atuais = novos, textos
        return confirmado

    def avisado(self):
        self.conhecidos.update(dict.fromkeys(self.atuais, 0))
        self.novos = set()


def ler(ocr, imagem, confianca=0.0):
    r = ocr(imagem, use_cls=False)
    textos = r.txts or []
    notas = r.scores or [1.0] * len(textos)
    caixas = r.boxes if r.boxes is not None else []
    return [(x, c) for x, n, c in zip(textos, notas, caixas) if n >= confianca]


def realcar(img):
    # Gerador: níveis do mais escuro ao mais claro; cada um só é calculado se o anterior falhou
    escuro = img.max(axis=2)
    for limite in REALCE_ESCURO:
        if cv2.countNonZero((escuro < limite).view(np.uint8)) < escuro.size * RAZAO_PRETO_MIN:
            continue
        canal = cv2.convertScaleAbs(escuro, alpha=255 / limite)
        yield cv2.merge((canal, canal, canal))


def enviar(texto, imagem=None, everyone=True):
    payload = {
        "content": ("@everyone " if everyone else "") + texto,
        "allowed_mentions": {"parse": ["everyone"] if everyone else []},
    }
    arquivos = None
    if imagem is not None:
        jpg = cv2.imencode(".jpg", imagem, [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()
        arquivos = {"files[0]": ("print.jpg", jpg, "image/jpeg")}

    for _ in range(3):
        try:
            r = requests.post(
                WEBHOOK_URL,
                data={"payload_json": json.dumps(payload)},
                files=arquivos,
                timeout=15
            )
        except requests.RequestException as erro:
            log("!", AMARELO, f"Falha ao enviar: {type(erro).__name__}")
            time.sleep(2)
            continue

        if r.status_code == 429:
            time.sleep(r.json().get("retry_after", 2))
            continue

        if r.ok:
            return True

        log("✖", VERMELHO, f"Discord recusou: {r.status_code} {r.text}")
        return False

    return False


def main():
    if "--teste" in sys.argv:
        ok = enviar("✅ Teste do monitor funcionando!", everyone=False)
        print("Enviado!" if ok else "Não foi enviado.")
        return

    ocr = RapidOCR(params={
        "Det.limit_type": "max",
        "Det.limit_side_len": 2000,
        "EngineConfig.onnxruntime.use_dml": USAR_PLACA_DE_VIDEO,
    })

    logging.getLogger("RapidOCR").setLevel(logging.ERROR)

    historico = {r: deque(maxlen=3) for r, ativa in AVISAR.items() if ativa}
    ultimo = {}
    ultimo_status = 0
    ultimo_realce = 0
    secret_escuro = False
    nomes = NomesDoSecret()

    gpu = USAR_PLACA_DE_VIDEO and "DmlExecutionProvider" in onnxruntime.get_available_providers()

    painel([
        ("Motor", "Placa de vídeo" if gpu else "Processador"),
        ("Alertas", f"{len(historico)} raridade(s) ativa(s)"),
        ("Autor", "karausnreturn · https://github.com/karausnreturn"),
        ("Discord", "https://discord.gg/B3MNnEGJpH"),
    ])
    log("✔", VERDE, "Monitor ligado! Pode ir para o jogo. (Ctrl+C para parar)")

    with mss.MSS() as sct:
        tela = sct.monitors[MONITOR]
        esquerda, topo, direita, baixo = AREA

        regiao = {
            "left": tela["left"] + int(tela["width"] * esquerda),
            "top": tela["top"] + int(tela["height"] * topo),
            "width": int(tela["width"] * (direita - esquerda)),
            "height": int(tela["height"] * (baixo - topo)),
        }

        escala = min(1.0, LARGURA_LEITURA / tela["width"])

        while True:
            titulo = janela_da_frente()

            if any(nome in titulo for nome in JANELAS_IGNORADAS):
                status(AMARELO, "Pausado: volte para o jogo")
                time.sleep(0.2)
                continue

            inicio = time.time()

            img = np.array(sct.grab(regiao))[:, :, :3].copy()
            menor = cv2.resize(
                img,
                None,
                fx=escala,
                fy=escala,
                interpolation=cv2.INTER_AREA
            )

            itens = ler(ocr, menor)
            contagem = contar([t for t, _ in itens])
            itens_secret = itens

            if "Secret" in contagem:
                if contagem["Secret"]:
                    secret_escuro = False
                elif inicio - ultimo_realce >= ESPERA_REALCE:
                    ultimo_realce = inicio
                    for extra in realcar(img):
                        lidos = ler(ocr, extra, CONFIANCA_REALCE)
                        contagem["Secret"] = contar([t for t, _ in lidos])["Secret"]
                        if contagem["Secret"]:
                            secret_escuro = True
                            # o nome do item pode ser claro e só aparecer na leitura normal
                            itens_secret = lidos + [(t, c / escala) for t, c in itens]
                            break
                elif secret_escuro:
                    # texto escuro só aparece no realce: leitura sem realce não significa que sumiu
                    del contagem["Secret"]

            for raridade, quantidade in contagem.items():
                antes = max(historico[raridade], default=0)
                historico[raridade].append(quantidade)

                novo = quantidade > antes
                espera = ESPERA_MINIMA

                if raridade == "Secret":
                    espera = ESPERA_SECRET
                    trocou = nomes.mudou(textos_do_secret(itens_secret))
                    novo = novo or trocou

                if novo and time.time() - ultimo.get(raridade, 0) >= espera:
                    ultimo[raridade] = time.time()
                    if raridade == "Secret":
                        nomes.avisado()

                    log("★", CIANO, "Detectado! Enviando aviso...")

                    threading.Thread(
                        target=enviar,
                        args=(
                            f"🌟 Apareceu **{raridade.upper()}** na tela!",
                            img if ENVIAR_PRINT else None,
                            MARCAR_EVERYONE
                        ),
                        daemon=True,
                    ).start()

            if time.time() - ultimo_status >= 1:
                ultimo_status = time.time()
                status(VERDE, f"Monitorando ({ultimo_status - inicio:.2f}s por leitura)")

            time.sleep(INTERVALO)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nMonitor encerrado.")