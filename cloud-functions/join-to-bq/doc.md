# Função `move_file_after_bq_load`

A função `move_file_after_bq_load` é uma função Cloud Function que é acionada por eventos do Google Cloud Storage. Ela carrega um arquivo CSV no BigQuery e, após o sucesso da carga, move o arquivo para outro bucket no Google Cloud Storage.

## Sumário
- [Objetivo](#objetivo)
- [Diagrama de Fluxo](#diagrama-de-fluxo)
- [Descrição dos Parâmetros](#descrição-dos-parâmetros)
- [Diagrama de Componentes](#diagrama-de-componentes)
- [Como Funciona](#como-funciona)
- [Considerações de Erro](#considerações-de-erro)
- [Referências](#referências)

## Objetivo

A função tem dois propósitos principais:
1. **Carregar dados em BigQuery**: Após o upload de um arquivo CSV no Google Cloud Storage, a função carrega esses dados em uma tabela do BigQuery.
2. **Movimentação de Arquivo**: Após o sucesso da operação de carga, o arquivo original é movido para outro bucket para arquivamento ou pós-processamento.
##
## Diagrama de Fluxo

Este diagrama mostra o fluxo da função, desde o evento de trigger até a movimentação do arquivo para o bucket de destino:

```mermaid
flowchart TD
    A[Arquivo enviado para GCS] --> B[Função Triggered]
    B --> C[Carregar dados no BigQuery]
    C -->|Sucesso| D[Mover arquivo para outro bucket]
    C -->|Falha| E[Log de Erro]
    D --> F[Deletar arquivo original no bucket]
    F --> G[Fim]
    E --> G
```
##
## Descrição dos Parâmetros
A função move_file_after_bq_load recebe dois parâmetros principais:

- data (dict): O payload do evento da Cloud Function. Contém informações como o nome do arquivo e o bucket de origem.

    - Exemplo: {"bucket": "nome-do-bucket", "name": "arquivo.csv"}
- context (google.cloud.functions.Context): Metadados do evento que acionou a função.

### Variáveis de Ambiente
A função também utiliza algumas variáveis de ambiente que precisam estar configuradas no ambiente do Google Cloud Functions:

- GCP_PRO: Nome do projeto do Google Cloud.
- DATASET: Nome do dataset no BigQuery onde os dados serão carregados.
- DESTINATION_BUCKET: Nome do bucket de destino para mover o arquivo após o carregamento no BigQuery.
##
## Diagrama de Componentes
Abaixo está o diagrama de componentes, que mostra a interação entre os serviços Google Cloud Storage e BigQuery:

```mermaid
classDiagram
    class GoogleCloudStorage {
        +trigger()
        +move_file()
        +delete_file()
    }

    class BigQuery {
        +load_table_from_uri()
    }

    class move_file_after_bq_load {
        +data: dict
        +context: google.cloud.functions.Context
        +move_file_after_bq_load()
    }

    move_file_after_bq_load --> GoogleCloudStorage : Usa
    move_file_after_bq_load --> BigQuery : Carrega dados
    GoogleCloudStorage --> Bucket : Move arquivo entre buckets
    GoogleCloudStorage --> Blob : Manipula arquivo
    BigQuery --> Table : Carrega dados CSV

```
##
## Como Funciona

1. **Trigger pelo Cloud Storage**: A função é acionada por eventos de criação de objetos no Google Cloud Storage.
2. **Carga no BigQuery**: O arquivo CSV que foi enviado ao bucket é carregado em uma tabela no BigQuery. O nome da tabela é derivado do nome do arquivo, retirando a parte do timestamp.
3. **Movimentação do Arquivo**: Após o sucesso da carga, o arquivo é movido para outro bucket de destino especificado pela variável de ambiente DESTINATION_BUCKET.
4. **Deleção do Arquivo Original**: Após a movimentação, o arquivo original no bucket de origem é deletado.

### Configurações de BigQuery
A função utiliza a configuração bigquery.LoadJobConfig para definir parâmetros como:

- `skip_leading_rows=1`: Pular a primeira linha (normalmente cabeçalhos).
- `source_format=bigquery.SourceFormat.CSV`: Especifica que o arquivo de origem é um CSV.

### Movimentação de Arquivos
Se o bucket de destino não existir, a função o cria automaticamente antes de mover o arquivo.

## Considerações de Erro
Se ocorrer algum erro durante o carregamento para o BigQuery ou na movimentação do arquivo, a exceção é capturada e o erro é registrado no log. Isso pode ocorrer, por exemplo, se o arquivo não estiver no formato esperado ou se houver problemas com as permissões do bucket de destino.

## Referências
- [Google Cloud Storage Documentation](https://cloud.google.com/storage/docs?hl=pt-br)
- [Google Cloud BigQuery Documentation](https://cloud.google.com/bigquery/docs?hl=pt-br)
- [README do projeto](../../README.md)

Esse arquivo `.md` documenta a função `move_file_after_bq_load`, explicando sua finalidade, fluxo de operação, interações com os serviços Google Cloud, além de diagramas Mermaid para ilustrar o processo e os componentes envolvidos.