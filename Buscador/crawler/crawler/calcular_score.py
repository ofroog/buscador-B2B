import mysql.connector

def identificar_nicho(texto):
    texto = texto.lower()
    if any(palavra in texto for palavra in ["moda", "roupa", "vestuário", "infantil"]):
        return "moda"
    elif any(palavra in texto for palavra in ["hardware", "computador", "notebook", "placa", "gamer"]):
        return "tecnologia"
    elif any(palavra in texto for palavra in ["cosmético", "beleza", "cabelo", "maquiagem"]):
        return "beleza"
    else:
        return "geral"  # fallback

def get_palavras_chave_por_nicho(nicho):
    return {
        "moda": ["atacado", "fábrica", "revenda", "moda", "infantil", "roupa", "vestuário"],
        "tecnologia": ["distribuidor", "fornecedor", "revenda", "hardware", "eletrônicos", "gamer"],
        "beleza": ["cosméticos", "beleza", "cabelo", "maquiagem", "estética", "atacado"],
        "geral": ["atacado", "distribuidor", "fornecedor", "revenda", "fábrica","alimentos","verduras"]
    }.get(nicho, [])

def calcular_score(nome, descricao, email, telefone):
    score = 0

    if email:
        score += 2
    if telefone:
        score += 2
    if nome:
        score += 1
    if descricao:
        score += 1

    texto = f"{nome} {descricao}".lower()
    nicho = identificar_nicho(texto)
    palavras_chave = get_palavras_chave_por_nicho(nicho)

    score += sum(1 for palavra in palavras_chave if palavra in texto)

    return min(score, 10)

def atualizar_scores():
    conn = mysql.connector.connect(
          host='database-1.cxokae4ignzv.sa-east-1.rds.amazonaws.com',
        port=3306,  
        user='admin',  
        password='Roogempresaadminroog1',
        database='newschema'   
    )
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, nome, descricao, email, telefone FROM fornecedores")
    fornecedores = cursor.fetchall()

    for fornecedor in fornecedores:
        score = calcular_score(
            fornecedor["nome"],
            fornecedor["descricao"],
            fornecedor["email"],
            fornecedor["telefone"]
        )

        cursor.execute(
            "UPDATE fornecedores SET score = %s WHERE id = %s",
            (score, fornecedor["id"])
        )

    conn.commit()
    cursor.close()
    conn.close()
    print("Scores atualizados com sucesso.")

if __name__ == "__main__":
    atualizar_scores()


