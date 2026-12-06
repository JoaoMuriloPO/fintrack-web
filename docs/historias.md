# Histórias de usuário — FinTrack Web

IDs `FT-xx` são usados nas tags dos testes do repositório `fintrack-web-tests`.

---

## FT-01 · Cadastro de usuário
**Como** visitante, **quero** criar uma conta **para** controlar minhas finanças.
- Nome obrigatório (mín. 2 caracteres), e-mail válido, senha com no mínimo 6 caracteres.
- E-mail já cadastrado → mensagem "E-mail já cadastrado".
- Após o cadastro, o usuário é levado ao login.
- Toda conta nova já vem com as categorias: Salário, Alimentação, Transporte, Moradia e Lazer.

## FT-02 · Login e logout
- Login correto leva ao Dashboard e mostra "Olá, {nome}".
- Credenciais erradas → "E-mail ou senha inválidos".
- Acessar `/dashboard` sem login redireciona para `/login`.
- Botão "Sair" encerra a sessão.

## FT-03 · Lançamentos
**Como** usuário, **quero** registrar receitas e despesas **para** saber para onde vai meu dinheiro.
- Descrição com mín. 3 caracteres; valor maior que zero; categoria obrigatória.
- Data no máximo 30 dias no futuro.
- Lançamento aparece na lista e atualiza os totais na hora.
- É possível excluir um lançamento.

## FT-04 · Resumo do mês
- Mostra receitas, despesas e saldo (receitas − despesas) do mês selecionado.
- Trocar o mês no filtro atualiza totais e lista.

## FT-05 · Categorias e orçamento
- Nome com mín. 2 caracteres, sem repetir para o mesmo usuário.
- Limite mensal opcional (se informado, maior que zero).
- Não pode excluir categoria que tem lançamentos.
- Dashboard mostra o consumo do orçamento:
  - abaixo de 80% → ok (barra verde)
  - de 80% a 100% → "⚠️ Atenção: 80% do limite atingido"
  - acima de 100% → "🚨 Limite estourado!"
