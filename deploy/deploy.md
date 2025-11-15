# Gerenciamento de Recursos no Google Cloud Platform

Este projeto contém scripts para gerenciar o deploy e a desinstalação de recursos no Google Cloud Platform (GCP), incluindo **Cloud Functions**, **Cloud Run**, e **Google Container Registry**. O processo é totalmente automatizado e controlado por três scripts principais: `deploy-resources.sh`, `undeploy-resources.sh`, e `manage-gcp.sh`.

## Sumário

- [Objetivo](#objetivo)
- [Componentes](#componentes)
  - [Estrtura da Pasta](#estrutura-da-pasta)
  - [Arquivos](#arquivos) 
- [Diagrama de Fluxo](#diagrama-de-fluxo)
- [Descrição das Variáveis](#descrição-das-variáveis)
  - [Variáveis do Arquivo de Configuração (config.json)](#variáveis-do-arquivo-de-configuração)
  - [Variáveis para o Deploy (deploy-resources.sh)](#variáveis-do-arquivo-de-deploy) 
- [Passos dos Scripts](#passos-dos-scripts)
  - [Deploy (deploy-resources.sh)](#deploy)
  - [Undeploy (undeploy-resources.sh)](#undeploy)
  - [Gerenciamento (manage-gcp.sh)](#gerenciamento)
- [Diagrama de Componentes](#diagrama-de-componentes)
- [Considerações Finais](#considerações-finais)
- [Referências](#referências)

## Objetivo

O objetivo dos scripts é automatizar o **deploy**, **desinstalação** e **gerenciamento** de recursos no Google Cloud, garantindo que as funções e serviços sejam implantados corretamente e que sua remoção ocorra de maneira ordenada quando necessário.

## Componentes

### Estrutura da Pasta
```bash
deploy/                     
  ├── config.json             # Arquivo de configuração para o deploy
  ├── deploy-resources.sh     # Script de deploy dos recursos no GCP
  ├── undeploy-resources.sh   # Script de undeploy dos recursos no GCP
  ├── manage-gcp.sh           # Script de gerenciamento dos recursos necessários no GCP
  └── deploy.md               # Documentação detalhada do script de deploy
```

### Arquivos:
1. **`config.json`**: Arquivo de configuração que contém as variáveis necessárias para o deploy e undeploy.
2. **`deploy-resources.sh`**: Script de deploy que lê as variáveis do `config.json` e executa o deploy de cada componente.
3. **`undeploy-resources.sh`**: Script para desinstalar os componentes implantados.
4. **`manage-gcp.sh`**: Script principal que gerencia o ciclo completo de deploy e undeploy, baseado no parâmetro fornecido (`install` ou `uninstall`).

## Diagrama de Fluxo

### deploy-resources.sh
Este diagrama ilustra o fluxo de execução do script de deploy (`deploy-resources.sh`):

```mermaid
flowchart TD
    A[Iniciar Script de Deploy] --> B[Ler Configurações do Arquivo JSON]
    B --> C[Definir Variáveis]
    C --> D[Navegar para Diretório da Função 1]
    D --> E[Deploy da Função 1 - list_concate]
    E --> F[Navegar para Diretório da Função 2]
    F --> G[Deploy da Função 2 - move_file_after_bq_load]
    G --> H[Navegar para Diretório Cloud Run]
    H --> I[Build e Enviar Imagem Docker]
    I --> J[Deploy do Serviço Cloud Run]
    J --> K[Verificar Status de Todos os Componentes]
    K --> L[Finalizar Script]
```
### undeploy-resources.sh
O fluxo de execução para o script de undeploy (undeploy-resources.sh) segue o seguinte diagrama:
```mermaid
flowchart TD
    A[Iniciar Script de Undeploy] --> B[Ler Configurações do Arquivo JSON]
    B --> C[Verificar Existência dos Componentes]
    C --> D[Remover Função 1 se existir]
    D --> E[Remover Função 2 se existir]
    E --> F[Remover Serviço Cloud Run se existir]
    F --> G[Remover Imagem Docker se existir]
    G --> H[Finalizar Script]
```
### manage-gcp.sh
O script manage-gcp.sh gerencia tanto o deploy quanto o undeploy, baseado no parâmetro de entrada. Aqui está o fluxo de decisão:
```mermaid
flowchart TD
    A[Iniciar Script manage-gcp.sh] --> B[Verificar Parâmetro]
    B -->|install| C[Executar Deploy]
    B -->|uninstall| D[Executar Undeploy]
    C --> E[Verificar Status dos Componentes]
    D --> E
    E --> F[Finalizar Script]
```

## Descrição das Variáveis

As seguintes variáveis são usadas para definir informações essenciais para o deploy:

### Variáveis do Arquivo de Configuração
- `GCP_PROJECT`: Nome do projeto GCP onde os recursos serão implantados.
- `SERVICE_ACCOUNT`: Conta de serviço usada para autenticação e autorização.
- `REGION`: Região onde os recursos serão implantados.
- `FUNCTION_NAME_1`: Nome da função list_concate no Cloud Functions.
- `FUNCTION_NAME_2`: Nome da função move_file_after_bq_load no Cloud Functions.
- `BUCKET_NAME_TRIGGER`: Nome do bucket GCS que aciona a função move_file_after_bq_load.
- `JOIN_DATASET: Nome do dataset BigQuery usado pela função move_file_after_bq_load.
- `IMAGE_NAME`: Nome da imagem Docker usada no Cloud Run.

### Variáveis do arquivo de Deploy
- `LOG_FILE`: Arquivo de log que captura as saídas do script, incluindo sucessos e falhas.
- `BASE_DIR`: Diretório base do projeto.
- `FUNCTION1_DIR`: Diretório da primeira função (list_concate).
- `FUNCTION2_DIR`: Diretório da segunda função (move_file_after_bq_load).
- `CLOUD_RUN_DIR`: Diretório do serviço Cloud Run.

## Passos dos Scripts
### Deploy
1. **Ler Configurações:** Carrega as configurações do arquivo config.json.
2. **Navegação e Deploy:**
    - Navega para o diretório de cada componente (funções e Cloud Run).
    - Executa o comando gcloud functions deploy para as funções e gcloud run deploy para o Cloud Run.
3. **Verificação Pós-Deploy:**
    - Verifica se cada componente foi implantado corretamente e registra o status no arquivo de log.
### Undeploy
1. **Ler Configurações:** Carrega as configurações do arquivo config.json.
2. **Verificar Existência:**
  - Verifica se os componentes já existem antes de tentar removê-los.
3. **Remoção:**
  - Remove os componentes usando gcloud functions delete e gcloud run services delete.
4. **Verificação Pós-Remoção:**
  - Verifica se os componentes foram removidos corretamente e registra o status.

### Gerenciamento (manage-gcp.sh)
O script manage-gcp.sh gerencia tanto o deploy quanto o undeploy, permitindo alternar entre as operações com base no parâmetro passado (install ou uninstall).
  - install: Executa o script deploy-resources.sh.
  - uninstall: Executa o script undeploy-resources.sh.

## Diagrama de Componentes
O diagrama abaixo mostra os componentes que são implantados pelo script:
```mermaid
classDiagram
    class GCP {
        CloudFunctions
        CloudRun
        CloudStorage
        BigQuery
    }

    class ScriptDeGerenciamento {
        +deploy()
        +undeploy()
    }

    ScriptDeGerenciamento --> CloudFunctions : Implanta ou Remove Funções
    ScriptDeGerenciamento --> CloudRun : Implanta ou Remove Serviço
    CloudFunctions --> CloudStorage : Trigger via bucket GCS
    CloudFunctions --> BigQuery : Carrega dados no BigQuery
    CloudRun --> GoogleContainerRegistry : Build e envia imagem

```
### Componentes
1. **Cloud Functions**:
- Funções `list_concate` e `move_file_after_bq_load` são implantadas para processamento de arquivos e carregamento no BigQuery.

2. **Cloud Run**:
- Um serviço é implantado usando uma imagem Docker construída localmente e enviada ao Google Container Registry.

3. **Google Cloud Storage (GCS)**:
- O bucket do GCS aciona a função move_file_after_bq_load sempre que um arquivo CSV é carregado.

4. **BigQuery**:
- O BigQuery é usado pela função move_file_after_bq_load para carregar os dados do CSV após o trigger.

## Considerações Finais
O script está configurado para registrar todo o processo de deploy em um arquivo de log, que é nomeado automaticamente com base na data e hora de execução.
Cada comando executado no script é verificado pela função check_status para garantir que, em caso de erro, o script pare imediatamente e registre o erro no log.

O scrip usa o `jq` para fazer o parse de JSONs.
Se você ainda não tiver jq instalado no seu ambiente local, instale-o usando os comandos abaixo:

No Ubuntu/Debian:

```bash
sudo apt-get install jq
```
No Mac (usando Homebrew):

```bash
brew install jq
```
No Windows, você pode usar o `chocolatey` para instalar o jq.
```bash
choco install jq
```

## Referências
- [Google Cloud Functions Documentation](https://cloud.google.com/functions/docs?hl=pt-br)
- [Google Cloud Run Documentation](https://cloud.google.com/run/docs?hl=pt-br)
- [Google Cloud SDK Documentation](https://cloud.google.com/sdk/docs?hl=pt-br)
- [README do projeto](./README.md)