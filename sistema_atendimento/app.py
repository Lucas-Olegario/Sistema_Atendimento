from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os

# Configura caminhos absolutos para garantir que o Flask ache as pastas templates e static
base_dir = os.path.abspath(os.path.dirname(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(base_dir, 'templates'),
    static_folder=os.path.join(base_dir, 'static')
)

# Chave secreta necessária para criptografar as sessões (cookies de login)
app.secret_key = "uma_chave_secreta_muito_segura_e_aleatoria"

# Configura o banco para ser criado exatamente na raiz do projeto (ou pasta instance)
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(base_dir, "database.sqlite")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)


# MODELOS DO BANCO DE DADOS (SQLAlchemy)

class Usuario(db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    senha = db.Column(db.String(200), nullable=False)
    # Relacionamento: traz as mensagens associadas ao usuário
    mensagens = db.relationship('Mensagem', backref='usuario', lazy=True)

class Mensagem(db.Model):
    __tablename__ = 'mensagens'
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    remetente = db.Column(db.String(20), nullable=False) # 'cliente' ou 'chatbot'
    conteudo = db.Column(db.Text, nullable=False)


# LÓGICA DO CHATBOT 

def responder_cliente(mensagem):
    msg = mensagem.lower().strip()
    
    # Tratamento de erro básico (Prevenção)
    if not msg:
        return "Por favor, envie uma mensagem válida para que eu possa te ajudar."

    # Base de conhecimento do robô (Respostas pré-programadas)
    FAQ = {
        "oi": "Olá! Sou o assistente virtual do suporte. Como posso te ajudar hoje? (Opções: Suporte, Financeiro, Horário, Contato, Reclamação)",
        "olá": "Olá! Sou o assistente virtual do suporte. Como posso te ajudar hoje? (Opções: Suporte, Financeiro, Horário, Contato, Reclamação)",
        "bom dia": "Bom dia! Tudo bem? Como posso te ajudar hoje?",
        "boa tarde": "Boa tarde! Tudo bem? Como posso te ajudar hoje?",
        "boa noite": "Boa noite! Tudo bem? Como posso te ajudar hoje?",
        
        "suporte": "Entendido. Qual é o problema técnico que você está enfrentando? Descreva se é uma falha no sistema, erro de login ou lentidão.",
        "técnico": "Entendido. Qual é o problema técnico que você está enfrentando? Descreva se é uma falha no sistema, erro de login ou lentidão.",
        "ajuda": "Estou aqui para ajudar! Você pode digitar 'suporte' para problemas técnicos ou 'financeiro' para falar sobre pagamentos.",
        
        "financeiro": "Para questões financeiras (segunda via de boleto, pagamentos ou estorno), por favor, digite seu CPF ou número do contrato para agilizarmos o atendimento humano.",
        "boleto": "Você pode emitir a segunda via do seu boleto direto no nosso portal do cliente. Caso precise de ajuda manual, aguarde um atendente financeiro.",
        "pagamento": "Para confirmar um pagamento, envie o comprovante por aqui e um atendente humano fará a validação em até 2 horas.",
        
        "horário": "Nosso horário de atendimento com atendentes humanos é de Segunda a Sexta, das 09h às 18h.",
        "funcionamento": "Nosso horário de atendimento com atendentes humanos é de Segunda a Sexta, das 09h às 18h.",
        
        "contato": "Você também pode falar conosco pelo WhatsApp no número (11) 99999-9999 ou pelo e-mail: suporte@empresa.com.",
        "telefone": "Você também pode falar conosco pelo WhatsApp no número (11) 99999-9999 ou pelo e-mail: suporte@empresa.com.",
        "e-mail": "Nosso e-mail oficial de atendimento é suporte@empresa.com. Respondemos em até 24 horas úteis.",
        
        "reclamação": "Lamentamos pelo transtorno. Por favor, relate o ocorrido detalhadamente para que eu possa encaminhar este chamado diretamente para a nossa diretoria de qualidade.",
        "ruim": "Lamentamos pelo transtorno. Por favor, relate o ocorrido detalhadamente para que eu possa encaminhar este chamado diretamente para a nossa diretoria de qualidade.",
        
        "obrigado": "Por nada! Fico feliz em ajudar. Se precisar de mais alguma coisa, é só chamar.",
        "valeu": "Por nada! Fico feliz em ajudar. Se precisar de mais alguma coisa, é só chamar.",
        "tchau": "Atendimento encerrado. Obrigado por entrar em contato! Se precisar, basta fazer login novamente.",
        "sair": "Atendimento encerrado. Obrigado por entrar em contato! Se precisar, basta fazer login novamente."
    }

    # Varre o dicionário procurando se a palavra-chave está contida na mensagem do cliente
    for chave, resposta in FAQ.items():
        if chave in msg:
            return resposta

    # Resposta padrão caso o robô não mapeie nenhuma palavra-chave
    return "Desculpe, sou um robô de triagem e não entendi muito bem. Você poderia tentar reescrever usando palavras mais simples? (Exemplo: 'suporte', 'financeiro', 'horário')"


# ROTAS DE AUTENTICAÇÃO (LOGIN / CADASTRO)

@app.route('/', methods=['GET', 'POST'])
def login():
    # Se o usuário já estiver logado, manda direto para o chat
    if 'usuario_id' in session:
        return redirect(url_for('chat'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        senha = request.form.get('senha', '').strip()
        acao = request.form.get('acao') # Verifica se clicou em Entrar ou Cadastrar

        # Tratamento de erro obrigatório: Dados em branco
        if not username or not senha:
            flash("Usuário e senha não podem estar em branco.", "erro")
            return render_template('login.html')

        if acao == 'cadastrar':
            # Verifica se usuário já existe
            usuario_existe = Usuario.query.filter_by(username=username).first()
            if usuario_existe:
                flash("Este nome de usuário já está cadastrado.", "erro")
                return render_template('login.html')
            
            # Cria novo usuário com senha criptografada
            nova_senha_hash = generate_password_hash(senha)
            novo_usuario = Usuario(username=username, senha=nova_senha_hash)
            db.session.add(novo_usuario)
            db.session.commit()
            flash("Cadastro realizado com sucesso! Faça o login.", "sucesso")
            return render_template('login.html')

        elif acao == 'login':
            usuario = Usuario.query.filter_by(username=username).first()
            # Tratamento de erro: Usuário não cadastrado ou senha incorreta
            if not usuario or not check_password_hash(usuario.senha, senha):
                flash("Usuário não cadastrado ou senha incorreta.", "erro")
                return render_template('login.html')
            
            # Salva os dados na sessão do navegador (Logado com sucesso)
            session['usuario_id'] = usuario.id
            session['username'] = usuario.username
            return redirect(url_for('chat'))

    return render_template('login.html')


# ROTAS DO CHAT 

@app.route('/chat')
def chat():
    # Sistema de Login: Apenas usuários logados acessam o sistema
    if 'usuario_id' not in session:
        flash("Acesso negado. Por favor, faça login primeiro.", "erro")
        return redirect(url_for('login'))
    
    # Recupera o histórico de mensagens deste usuário
    historico = Mensagem.query.filter_by(usuario_id=session['usuario_id']).all()
    return render_template('chat.html', mensagens=historico, username=session['username'])

@app.route('/enviar', methods=['POST'])
def enviar():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))

    texto_mensagem = request.form.get('mensagem', '').strip()

    # Tratamento de erro obrigatório: Dados em branco
    if not texto_mensagem:
        flash("A mensagem não pode estar vazia.", "chat_erro")
        return redirect(url_for('chat'))

    try:
        # 1. Salva a mensagem do cliente
        msg_cliente = Mensagem(usuario_id=session['usuario_id'], remetente='cliente', conteudo=texto_mensagem)
        db.session.add(msg_cliente)

        # 2. Gera e salva a resposta do chatbot
        resposta_bot = responder_cliente(texto_mensagem)
        msg_bot = Mensagem(usuario_id=session['usuario_id'], remetente='chatbot', conteudo=resposta_bot)
        db.session.add(msg_bot)

        db.session.commit()
    except Exception:
        db.session.rollback()
        flash("Erro de conexão ao salvar no banco de dados.", "chat_erro")

    return redirect(url_for('chat'))

@app.route('/logout')
def logout():
    session.clear() # Limpa os dados de login
    return redirect(url_for('login'))

# Inicialização do banco e do servidor
if __name__ == '__main__':
    with app.app_context():
        db.create_all() # Cria as tabelas automaticamente no arquivo .sqlite se não existirem
    app.run(debug=True, port=5000)