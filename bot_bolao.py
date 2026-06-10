
import sqlite3
import os

print("Iniciando...")

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

print("Imports OK")

PEDIR_NOME = 1

TOKEN = "TOKEN = os.environ["BOT_TOKEN"]"
BANCO = "bolao.db"


def inicializar_banco():

    conn = sqlite3.connect(BANCO)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS votos (
            telegram_id TEXT PRIMARY KEY,
            nome TEXT,
            username TEXT,
            palpite TEXT
        )
    """)

    conn.commit()
    conn.close()


def buscar_voto(telegram_id):

    conn = sqlite3.connect(BANCO)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT nome, username, palpite
        FROM votos
        WHERE telegram_id = ?
        """,
        (telegram_id,)
    )

    resultado = cursor.fetchone()

    conn.close()

    return resultado


def salvar_voto(
    telegram_id,
    nome,
    username,
    palpite
):

    conn = sqlite3.connect(BANCO)
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO votos
        (
            telegram_id,
            nome,
            username,
            palpite
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            telegram_id,
            nome,
            username,
            palpite
        )
    )

    conn.commit()
    conn.close()

SELECOES = [
    "África do Sul",
    "Arábia Saudita",
    "Argélia",
    "Austrália",
    "Áustria",
    "Bélgica",
    "Bósnia e Herzegovina",
    "Cabo Verde",
    "Catar",
    "Colômbia",
    "Costa do Marfim",
    "Croácia",
    "Curuçau",
    "Egito",
    "Equador",
    "Escócia",
    "Gana",
    "Haiti",
    "Holanda",
    "Iraque",
    "Japão",
    "Jordânia",
    "Marrocos",
    "Noruega",
    "Nova Zelândia",
    "Panamá",
    "Paraguai",
    "RD do Congo",
    "República da Coreia",
    "RI do Irã",
    "Senegal",
    "Suécia",
    "Suíça",
    "Tchéquia",
    "Tunísia",
    "Turquia",
    "Uzbequistão",
    "Brasil",
    "Argentina",
    "França",
    "Espanha",
    "Alemanha",
    "Portugal",
    "Inglaterra",
    "Uruguai"
]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = str(update.effective_user.id)

    voto = buscar_voto(user_id)

    if voto:

        nome, username, palpite = voto

        await update.message.reply_text(
            f"Você já registrou seu palpite.\n\n"
            f"Nome: {nome}\n"
            f"Palpite: {palpite}"
        )

        return ConversationHandler.END

    await update.message.reply_text(
        "👋 Bem-vindo ao Bolão da Copa!\n\n"
        "Digite seu nome completo:"
    )

    return PEDIR_NOME

async def receber_nome(update: Update, context: ContextTypes.DEFAULT_TYPE):

    nome = update.message.text.strip()

    context.user_data["nome"] = nome

    teclado = []

    for selecao in SELECOES:
        teclado.append(
            [InlineKeyboardButton(selecao, callback_data=selecao)]
        )

    markup = InlineKeyboardMarkup(teclado)

    await update.message.reply_text(
        f"Obrigado, {nome}!\n\n"
        "🏆 Escolha a seleção campeã:",
        reply_markup=markup
    )

    return ConversationHandler.END

async def votar(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query

    await query.answer()

    user = query.from_user

    user_id = str(user.id)

    if buscar_voto(user_id):

        await query.edit_message_text(
            "Você já registrou seu voto."
        )

        return

    nome = context.user_data.get(
        "nome",
        "Não informado"
    )

    salvar_voto(
        str(user.id),
        nome,
        user.username,
        query.data
    )

    await query.edit_message_text(
        f"✅ Palpite registrado!\n\n"
        f"Nome: {nome}\n"
        f"🏆 {query.data}\n\n"
        f"ID Telegram: {user.id}"
    )
    
async def resultado(update: Update, context: ContextTypes.DEFAULT_TYPE):

    conn = sqlite3.connect(BANCO)

    cursor = conn.cursor()

    cursor.execute("""
        SELECT palpite, COUNT(*)
        FROM votos
        GROUP BY palpite
        ORDER BY COUNT(*) DESC
    """)

    ranking = cursor.fetchall()

    cursor.execute("""
        SELECT COUNT(*)
        FROM votos
    """)

    total = cursor.fetchone()[0]

    conn.close()

    if total == 0:

        await update.message.reply_text(
            "Nenhum voto registrado."
        )

        return

    mensagem = "🏆 RESULTADO PARCIAL DO BOLÃO\n\n"

    for selecao, quantidade in ranking:

        mensagem += (
            f"{selecao}: "
            f"{quantidade} voto(s)\n"
        )

    mensagem += f"\nTotal de participantes: {total}"

    await update.message.reply_text(mensagem)


def main():
    inicializar_banco()

    app = Application.builder().token(TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            PEDIR_NOME: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    receber_nome
                )
            ]
        },
        fallbacks=[]
    )

    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(votar))
    app.add_handler(CommandHandler("resultado", resultado))

    print("Bot online...")

    app.run_polling()

if __name__ == "__main__":
    main()
