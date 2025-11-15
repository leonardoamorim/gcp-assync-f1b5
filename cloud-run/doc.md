# GCS Orchestrator API

Este projeto consiste em uma API Flask que processa arquivos armazenados em um bucket do Google Cloud Storage (GCS) em lotes, utilizando processamento assíncrono e threads para otimizar o envio de arquivos para um endpoint específico. 

## Sumário
- [Funcionalidades](#funcionalidades)
- [Estrutura do Código](#estrutura-do-código)
- [Diagrama de Fluxo](#diagrama-de-fluxo)
- [Diagrama de Componentes](#diagrama-de-componentes)
- [Executando a Aplicação](#executando-a-aplicação)
- [Referências](#referências)

## Funcionalidades

1. **Processamento em Lotes**: O sistema permite dividir os arquivos do bucket em lotes e processá-los assíncronamente, com a possibilidade de definir limites de execução simultânea.
2. **Callback para Feedback**: Ao final do processamento, um callback é enviado para uma URL fornecida pelo usuário, contendo o status e os resultados do processamento.
3. **Validação de Bill**: Uma função verifica a validade do código "bill" antes de iniciar o processo.
4. **Processamento Assíncrono com aiohttp**: Usa `aiohttp` para fazer requisições HTTP de forma assíncrona, permitindo maior eficiência e paralelismo.

## Estrutura do Código

### Classes e Funções

- **ORCH_DSP_GCS**: Classe responsável por gerenciar os arquivos no GCS, criando lotes para processamento.
    - get_list_files(): Retorna a lista de arquivos do bucket.
    - get_bach_num(): Calcula o número total de lotes.
    - get_yield_lotes(): Gera lotes de arquivos para processamento.
####
- **send_file**: Função assíncrona que envia um lote de arquivos para o endpoint fornecido.
####
- **orch_call_functions**: Função que orquestra o envio dos lotes para o endpoint, gerencia o tempo de execução e o número de instâncias paralelas.
####
- **send_callback**: Função que envia os resultados do processamento via callback.
####
- **process_in_background**: Função que gerencia o processamento em uma thread separada, chamando a orquestração dos lotes e o callback ao final.
####
- **check_bill**: Função que valida o código "bill" fornecido na requisição.
####
- **/process Endpoint**: Rota Flask que recebe a requisição e inicia o processamento dos arquivos em segundo plano.


## Diagrama de Fluxo

Este diagrama representa o fluxo de processamento desde o recebimento da requisição até o envio do callback.

```mermaid
flowchart TD
    A[Receber Requisição POST /process] --> B{Validar Input}
    B -->|Input Válido| C[Iniciar Thread de Processamento]
    B -->|Input Inválido| E[Retornar Erro 400]
    C --> F[Processar Lotes de Arquivos]
    F --> G{Limite de Lotes Atingido?}
    G -->|Sim| H[Enviar Callback de Sucesso]
    G -->|Não| I[Continuar Processando Lotes]
    H --> J[Fim]
    I --> F
    F --> K[Enviar Lote ao Endpoint]
    K --> L[Receber Resposta do Endpoint]
    L --> G
```
## Diagrama de Componentes

O diagrama abaixo representa os componentes principais da aplicação e suas interações:

```mermaid
classDiagram
    class FlaskApp {
      +POST /process()
      +run()
    }

    class ORCH_DSP_GCS {
      +get_list_files()
      +get_bach_num()
      +get_yield_lotes()
    }

    class ProcessingThread {
      +process_in_background()
      +orch_call_functions()
      +send_callback()
    }

    FlaskApp --> ORCH_DSP_GCS : Instancia
    ProcessingThread --> ORCH_DSP_GCS : Usa
    FlaskApp --> ProcessingThread : Cria Thread
    ORCH_DSP_GCS --> GCS : Acessa bucket
    ProcessingThread --> Endpoint : Envia Lotes
    ProcessingThread --> CallbackURL : Envia Resultados

```

## Executando a Aplicação
### Pré-requisitos
- Python 3.8+
- Flask
- aiohttp
- Google Cloud Storage Client Library

### Como Executar
1) Clone o repositório: `git clone https://github.com/usuario/repositorio.git`

2) Instale as dependências: `pip install -r requirements.txt`

3) Configure as variáveis de ambiente para o Google Cloud Storage (autenticação): `export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your-service-account-file.json"`

4) Execute a aplicação: `python app.py`

### Exemplos de Uso
Enviar uma requisição para processar arquivos no bucket:
```
curl -X POST http://localhost:8080/process -H "Content-Type: application/json" -d '{
    "bucket_name": "nome-do-bucket",
    "folder": "pasta-no-bucket",
    "file_lote": 25,
    "assinc_lotes": 10,
    "max_instances": 500,
    "move": 0,
    "endpoint": "http://your-endpoint.com/process_files",
    "callback_url": "http://your-callback-url.com/result",
    "bill": "código-do-bill"
}'
```

## Referências
 - [Flask Documentation](https://www.google.com/search?q=Flask+Documentation&sourceid=chrome&ie=UTF-8#:~:text=Welcome%20to%20Flask,flask.palletsprojects.com)
 - [aiohttp Documentation](https://www.google.com/search?q=aiohttp+Documentatio&sca_esv=e9f73bb1e0685c40&sxsrf=ADLYWILRFCtRP2NMHDtoLpKw6OSykVE8SA%3A1728064926860&ei=ni0AZ7SPNOHJ5OUPkuTQiQg&ved=0ahUKEwi01vTAp_WIAxXhJLkGHRIyNIEQ4dUDCA8&uact=5&oq=aiohttp+Documentatio&gs_lp=Egxnd3Mtd2l6LXNlcnAiFGFpb2h0dHAgRG9jdW1lbnRhdGlvMggQABiABBjLATIGEAAYFhgeMgYQABgWGB4yCBAAGBYYHhgPMggQABgWGB4YDzIIEAAYgAQYogQyCBAAGIAEGKIEMggQABiABBiiBDIIEAAYgAQYogQyCBAAGIAEGKIESL8TUABY4Q9wAXgBkAEAmAGjAaAB0gOqAQMwLjO4AQPIAQD4AQL4AQGYAgSgAukDwgIHEAAYgAQYE8ICCBAAGBMYFhgewgIKEAAYExgWGB4YD5gDAJIHAzEuM6AH6BA&sclient=gws-wiz-serp#:~:text=Welcome%20to%20AIOHTTP%20%E2%80%94%20aiohttp,https%3A//docs.aiohttp.org)
 - [Google Cloud Storage Documentation](https://www.google.com/search?q=Google+Cloud+Storage+Documentation&sca_esv=e9f73bb1e0685c40&sxsrf=ADLYWIIfDtncyoLdDrysPv50Kw-oqkSuOg%3A1728064955237&ei=uy0AZ7bODd-_5OUPjPih0AY&ved=0ahUKEwj2l7jOp_WIAxXfH7kGHQx8CGoQ4dUDCA8&oq=Google+Cloud+Storage+Documentation&gs_lp=Egxnd3Mtd2l6LXNlcnAiIkdvb2dsZSBDbG91ZCBTdG9yYWdlIERvY3VtZW50YXRpb24yBRAAGIAEMggQABiABBjLATIGEAAYFhgeMgYQABgWGB4yCBAAGIAEGKIEMggQABiABBiiBDIIEAAYgAQYogQyCBAAGIAEGKIESNwOUABYAHAAeAGQAQCYAckCoAHJAqoBAzMtMbgBDMgBAPgBAvgBAZgCAaAC0gKYAwDiAwUSATEgQJIHAzMtMaAH4AQ&sclient=gws-wiz-serp#:~:text=links%20de%20sites-,Cloud%20Storage%20documentation,https%3A//cloud.google.com%20%E2%80%BA%20docs,-%C2%B7)
 - [README do projeto](../README.md)

Este arquivo `.md` fornece uma visão geral da aplicação, explicando as funcionalidades, diagramas de fluxo e componentes, além de instruções sobre como executar o projeto.
