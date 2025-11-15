
# DSP GCP Async Project

Este projeto contém um conjunto de recursos e funções que são implementados e implantados no Google Cloud Platform (GCP) para processar dados de maneira assíncrona, utilizando Cloud Functions e Cloud Run. O objetivo principal é orquestrar o processamento de arquivos CSV armazenados no Google Cloud Storage (GCS), realizando a concatenação, movimentação e carregamento dos dados no BigQuery.

## Sumário

- [Estrutura do Projeto](#estrutura-do-projeto)
- [Visão Geral](#visão-geral)
- [Diagrama de Fluxo do Projeto](#diagrama-de-fluxo-do-projeto)
- [Deploy](#deploy)
- [Componentes Principais](#componentes-principais)
  - [Funções Cloud Functions](#funções-cloud-functions)
  - [Serviço Cloud Run](#serviço-cloud-run)
- [Documentação](#documentação)
- [Referências](#referências)
- [Licença](#licença)

## Estrutura do Projeto

```bash
dsp-gcp-assync/
│
├── cloud-functions/            # Contém o código para as funções Cloud Functions
│   ├── join-csv/               # Função para concatenar arquivos CSV
│   └── join-to-bq/             # Função para carregar arquivos no BigQuery e mover arquivos no GCS
│
├── cloud-run/                  # Contém o código para o serviço Cloud Run
│
├── deploy/                     # Contém arquivos de configuração e documentação para o deploy
│
├── README.md                   # Documentação principal do projeto

```

## Visão Geral

O projeto é composto pelos seguintes componentes:

1. **Cloud Functions**:
    - **join-csv**: Uma função que concatena arquivos CSV armazenados no Google Cloud Storage e grava o resultado em um bucket de destino.
    - **join-to-bq**: Uma função que carrega os arquivos CSV no BigQuery após o upload e, em seguida, move ou deleta os arquivos no Google Cloud Storage.

2. **Cloud Run**:
    - Um serviço Docker que processa os arquivos de forma assíncrona, facilitando a escalabilidade e a gestão de recursos. Ele é o orquestrador que dá o star nos profcessos.

3. **Script de Deploy**:
    - O arquivo `config.json` contém as variáveis necessárias para o deploy dos recursos no GCP.
    - O arquivo `deploy-resources.sh` é um script Bash que automatiza o deploy dos componentes no GCP, configurando as Cloud Functions e o Cloud Run, além de gerenciar as permissões e o versionamento das imagens Docker.
    - O arquivo `undeploy-resources.sh` é um script Bash que automatiza o undeploy dos componentes no GCP.
    - O arquivo `manage-gcp.sh` é um script Bash que automatiza o gerenciamento/criação dos recursos necessários no GCP.

## Diagrama de Fluxo do Projeto

Abaixo está o diagrama de fluxo do projeto em Mermaid, que ilustra o processo geral desde a chegada dos arquivos no Google Cloud Storage até o processamento e movimentação dos dados:

```mermaid
flowchart TD
    Z[DHuO API] --> A 
    subgraph GoogleCloudStorage
    A[Arquivo CSV enviado ao bucket GCS]
    D[Arquivos CSV concatenado] --> T[Trigger]
    end
    
    S[Schedule] --> B
    subgraph CloudRun
    B[Processamento Assíncrono no Cloud Run]
    end
    
    subgraph CloudFunctions
    B --> C[Função 1: list_concate - Concatena CSVs em 1 de 90MB]
    C --> A
    C --> D
    T --> E[Função 2: move_file_after_bq_load - Move CSV e carrega no BigQuery]
    end

    subgraph BigQueryQuery
    E --> F[BigQuery - Tabela de Dados]
    end
    E --> G[Envia MSG de Status para Callback]
  
```

## Deploy

Para fazer o deploy dos recursos no GCP, execute o script `deploy-resources.sh` no diretório raiz do projeto:

```bash
bash deploy-resources.sh
```

Esse script fará o deploy das funções Cloud Functions e do serviço Cloud Run, além de registrar o processo em um arquivo de log.

### Passos do Deploy

1. **Deploy das Funções Cloud Functions**:
    - O script realiza o deploy de duas funções:
        - `list_concate`: Para leitura e concatenação de arquivos CSV.
        - `move_file_after_bq_load`: Para carregar arquivos no BigQuery e mover ou deletar arquivos do Google Cloud Storage.

2. **Deploy do Cloud Run**:
    - Após a construção e envio da imagem Docker, o serviço Cloud Run é implantado para o processamento assíncrono dos dados.

3. **Log de Deploy**:
    - Todas as ações realizadas pelo script são registradas em um arquivo de log para fácil auditoria e monitoramento.

## Componentes Principais

### Funções Cloud Functions

- **list_concate**: Função que lê arquivos CSV do GCS, concatena os dados e os armazena no bucket de destino.
- **move_file_after_bq_load**: Função que é acionada quando um arquivo é carregado no GCS, realizando o carregamento dos dados no BigQuery e a movimentação ou deleção do arquivo original.

### Serviço Cloud Run

- Serviço que processa arquivos de forma assíncrona em um ambiente gerenciado pelo GCP, utilizando uma imagem Docker.

## Documentação

Cada função e script tem sua própria documentação detalhada em arquivos `.md`. Aqui estão os arquivos de documentação disponíveis:

1. Deploy:
- [deploy-resources.sh](./deploy/deploy.md)
2. Cloud Run:
- [cloud-run-app](./cloud-run/doc.md)
3. Cloud Function:
- [join-csv](./cloud-functions/join-csv/doc.md)
- [join-to-bq](./cloud-functions/join-to-bq/doc.md) 

## Referências

- [Google Cloud Functions](https://cloud.google.com/functions)
- [Google Cloud Run](https://cloud.google.com/run)
- [Google Cloud Storage](https://cloud.google.com/storage)
- [Google BigQuery](https://cloud.google.com/bigquery)


