# Funções `list_concate`, `write_files` e `moveFiles`

Este conjunto de funções trabalha em conjunto para processar, concatenar e mover arquivos CSV entre buckets no Google Cloud Storage. 

## Sumário
- [Objetivo](#objetivo)
- [Diagrama de Fluxo](#diagrama-de-fluxo)
- [Descrição das Funções](#descrição-das-funções)
  - [Função `list_concate`](#função-list_concate)
  - [Função `write_files`](#função-write_files)
  - [Função `moveFiles`](#função-movefiles)
- [Diagrama de Componentes](#diagrama-de-componentes)
- [Como Funciona](#como-funciona)
- [Referências](#referências)

## Objetivo

Este conjunto de funções tem como objetivo:

1. **Concatenar dados CSV**: A função `list_concate` lê vários arquivos CSV de um bucket, concatena os dados e os escreve em um novo arquivo CSV em um bucket de destino.
2. **Movimentar ou deletar arquivos**: A função `moveFiles` move ou deleta os arquivos originais após o processamento, dependendo do valor de um parâmetro.
3. **Gravação de Arquivos**: A função `write_files` escreve os dados concatenados em um novo arquivo CSV no bucket de destino.

## Diagrama de Fluxo

O fluxo de trabalho começa com a leitura dos arquivos CSV do bucket, seguida da concatenação dos dados e gravação no bucket de destino. Dependendo do valor do parâmetro `move`, os arquivos originais são movidos ou deletados.

```mermaid
flowchart TD
    A[Receber Requisição] --> B[Validar Input]
    B -->|Input Válido| C[Ler Arquivos CSV]
    C --> D[Concatenar Dados]
    D --> E[Gravar Arquivo Concatenado no Bucket Destino]
    E --> F{Valor de 'move'}
    F -->|move == 0| G[Manter Arquivos no Bucket Original]
    F -->|move == 1| H[Mover Arquivos para o Bucket Destino]
    F -->|move > 1| I[Mover e Deletar Arquivos Originais]
    G --> J[Fim]
    H --> J
    I --> J
    B -->|Input Inválido| K[Retornar Erro 400]
```

## Descrição das Funções
### Função list_concate
Esta função é responsável por:
- Ler uma lista de arquivos CSV de um bucket.
- Concatenar os dados em um único DataFrame.
- Gravar os dados concatenados em um novo arquivo CSV no bucket de destino.
- Mover ou deletar os arquivos originais com base no valor do parâmetro move.
- Parâmetros de Entrada:
    - `request (flask.Request)`: Contém as informações sobre os arquivos e buckets (em formato JSON).
- Retorno:
    - `tuple (dict, int)`: Um dicionário com o status da operação e uma mensagem, e um código HTTP.
##
### Função write_files
A função write_files escreve os dados concatenados em um arquivo CSV no bucket de destino.

- Parâmetros de Entrada:
    - `data (pandas.DataFrame)`: Dados a serem gravados no arquivo CSV.
    - `file_name (str)`: Nome do arquivo a ser criado no bucket de destino.
    - `bucket_destine (str)`: Nome do bucket de destino onde o arquivo será armazenado.
- Retorno:
    - `tuple (bool, str)`: Um booleano indicando o sucesso ou falha da operação e uma mensagem descritiva.
##
### Função moveFiles
A função moveFiles move ou deleta arquivos entre buckets no Google Cloud Storage, dependendo do valor do parâmetro move.

- Parâmetros de Entrada:
    - `move (int)`: Define a ação a ser tomada. 0 para manter os arquivos, 1 para mover, >1 para mover e deletar.
    - `list_files (list)`: Lista de nomes de arquivos a serem movidos ou deletados.
    - `bucket_name (str)`: Nome do bucket de origem.
- Retorno:
    - `tuple (bool, str)`: Um booleano indicando sucesso ou falha e uma mensagem descritiva.

##
## Diagrama de Componentes
O diagrama abaixo representa os componentes envolvidos no processo de leitura, concatenação e movimentação de arquivos entre buckets no Google Cloud Storage:
```mermaid
classDiagram
    class GoogleCloudStorage {
        +read_files()
        +move_files()
        +delete_files()
    }

    class list_concate {
        +request: flask.Request
        +list_concate()
    }

    class write_files {
        +data: pandas.DataFrame
        +file_name: str
        +bucket_destine: str
        +write_files()
    }

    class moveFiles {
        +move: int
        +list_files: list
        +bucket_name: str
        +moveFiles()
    }

    list_concate --> GoogleCloudStorage : Lê CSV
    list_concate --> write_files : Grava arquivos concatenados
    list_concate --> moveFiles : Move ou deleta arquivos
    write_files --> GoogleCloudStorage : Grava no bucket de destino
    moveFiles --> GoogleCloudStorage : Move ou deleta arquivos no bucket
```
##
## Como Funciona
1. **Validação do Input**: A função list_concate valida se o JSON recebido contém as informações necessárias, como file_name, list_files, e bucket_name.
2. **Leitura dos Arquivos**: A função lê cada arquivo CSV da lista fornecida do bucket de origem, carregando-os em DataFrames.
3. **Concatenação dos Dados**: Após ler todos os arquivos, os DataFrames são concatenados em um único conjunto de dados.
4. **Gravação no Bucket de Destino**: A função write_files grava os dados concatenados em um novo arquivo CSV no bucket de destino.
5. **Movimentação ou Deleção**: A função moveFiles move ou deleta os arquivos originais com base no valor do parâmetro move.

##
## Referências
- [Google Cloud Storage Documentation](https://cloud.google.com/storage/docs?hl=pt-br)
- [Pandas Documentation](https://pandas.pydata.org/docs/)
- [README do projeto](../../README.md)
