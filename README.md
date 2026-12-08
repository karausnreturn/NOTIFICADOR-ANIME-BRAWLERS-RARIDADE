# NOTIFICADOR DE RARIDADE PARA ANIME BRAWLERS -- GRATUITO

## 📢 Sobre o projeto

Este sistema foi desenvolvido para **uso público e gratuito**, sem qualquer finalidade comercial.

Se você comprou esta ferramenta de alguém, sinto informar, mas foi enganado. O projeto é totalmente **gratuito e open source**.

A ideia é simples: permitir que você acompanhe suas roletas sem precisar ficar olhando para a tela o tempo inteiro.

## ⚙️ Como funciona?

O sistema monitora continuamente a tela do Roblox, identifica as raridades configuradas por você e envia uma notificação pelo Discord quando encontra algo que corresponda aos critérios definidos.

Assim, você pode deixar o Roblox roletando enquanto realiza outras atividades, sem precisar ficar verificando manualmente se conseguiu alguma raridade.

## 🚀 Instalação e configuração

### 1. Configure o `config.json`

Abra o arquivo `config.json` com o Bloco de Notas ou o Visual Studio Code:

```json
{
  "webhook_url": "SUA WEBHOOK AQUI",
  "avisar": {
    "Common": false,
    "Rare": false,
    "Epic": false,
    "Legendary": false,
    "Mythical": false,
    "Secret": true
  }
}
```

| Campo | O que colocar |
|---|---|
| `webhook_url` | A Webhook de um canal do **seu** servidor (Editar canal → Integrações → Webhooks → Novo webhook → Copiar URL). |
| `avisar` | `true` para receber o aviso da raridade, `false` para desativar. |

Use `true` e `false` sempre em **minúsculo**. Não é preciso editar o `sistema.py`.

> ⚠️ Nunca compartilhe nem publique seu `config.json` com a webhook preenchida.

### 2. Instale (somente na primeira vez)

Execute `instalar.bat`. Ao terminar, o monitor abre automaticamente.

### 3. Nas próximas vezes

Execute apenas `start.bat` e deixe a tela do Roblox aberta com a roleta funcionando.

## 💻 Compatibilidade

- **Sistema operacional:** Windows.
- **Plataforma:** PC.
- **Notificações:** Discord Webhook.
- **Mobile:** Não disponível no momento.

> Atualmente, a ferramenta funciona exclusivamente em computadores, pois utiliza reconhecimento de texto diretamente na tela. Não existe suporte para dispositivos móveis.

## 🔓 Código aberto e gratuito

O código-fonte está disponível publicamente neste repositório.

**Não pague por algo que está sendo disponibilizado gratuitamente aqui.**

## 🔄 Atualizações e suporte

O projeto continuará recebendo atualizações sempre que possível.

As novidades, correções e melhorias serão disponibilizadas neste repositório ou em nosso servidor do Discord.

💬 **Entre na comunidade:**  
https://discord.gg/B3MNnEGJpH

---

<p align="center">
  Desenvolvido para a comunidade do Anime Brawlers ❤️
  <br>
  <strong>Gratuito. Open Source. Feito para todos (Até os ignorantes que humilham os outros de graça quando so querem ajuda).</strong>
</p>