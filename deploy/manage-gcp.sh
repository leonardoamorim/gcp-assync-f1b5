#!/bin/bash

# Script para gerenciar deploy e desinstalação de recursos no GCP


# Nome do arquivo de deploy e undeploy
DEPLOY_SCRIPT="deploy-resources.sh"
UNDEPLOY_SCRIPT="undeploy-resources.sh"

# Caminho do diretório onde este script está localizado
SCRIPT_DIR=$(dirname "$0")

# Verificar se o parâmetro foi passado corretamente
if [ -z "$1" ]; then
    echo "Uso: $0 [install|uninstall]"
    exit 1
fi

# Definindo a ação (install ou uninstall)
ACTION=$1

# Função para verificar se o Google Cloud SDK já está instalado
check_gcloud_sdk_installed() {
    if command -v gcloud &> /dev/null
    then
        echo "Google Cloud SDK já está instalado."
        return 0
    else
        return 1
    fi
}

# Função para instalar o SDK do Google Cloud
install_gcloud_sdk() {
    if check_gcloud_sdk_installed; then
        echo "Pulando instalação do SDK do Google Cloud."
    else
        echo "Instalando Google Cloud SDK..."
        curl https://sdk.cloud.google.com | bash
        exec -l $SHELL
        gcloud init
    fi
}

# Função para verificar se o usuário já está logado no GCP
check_gcloud_logged_in() {
    local current_account
    current_account=$(gcloud auth list --filter=status:ACTIVE --format="value(account)")
    if [ -n "$current_account" ]; then
        echo "Usuário já está logado no Google Cloud como $current_account."
        return 0
    else
        return 1
    fi
}

# Função para autenticar no GCP se o usuário não estiver logado
configure_gcp() {
    if check_gcloud_logged_in; then
        echo "Pulando o processo de login, pois o usuário já está autenticado."
    else
        echo "Autenticando no Google Cloud..."
        gcloud auth login
    fi

    echo "Definindo projeto no GCP..."
    gcloud config set project $GCP_PROJECT
    gcloud config set compute/region $REGION
}

# Carregando as variáveis de configuração do arquivo JSON
CONFIG_FILE="$SCRIPT_DIR/config.json"
if [ ! -f "$CONFIG_FILE" ]; then
    echo "Arquivo config.json não encontrado!"
    exit 1
fi

GCP_PROJECT=$(jq -r '.GCP_PROJECT' "$CONFIG_FILE")
SERVICE_ACCOUNT=$(jq -r '.SERVICE_ACCOUNT' "$CONFIG_FILE")
SERVICE_ACCOUNT_EMAIL="$SERVICE_ACCOUNT@$GCP_PROJECT.iam.gserviceaccount.com"
BUCKET_NAME=$(jq -r '.BUCKET_NAME' "$CONFIG_FILE")
BUCKET_NAME_TRIGGER=$(jq -r '.BUCKET_NAME_TRIGGER' "$CONFIG_FILE")
REGION=$(jq -r '.REGION' "$CONFIG_FILE")

# Verificando se as variáveis foram carregadas corretamente
if [ -z "$GCP_PROJECT" ] || [ -z "$SERVICE_ACCOUNT" ] || [ -z "$REGION" ] || [ -z "$BUCKET_NAME" ] || [ -z "$BUCKET_NAME" ]; then
    echo "Erro: Variáveis de configuração não foram carregadas corretamente!"
    exit 1
fi

# Função para verificar se existe o BUCKET_NAME no GCP
check_bucket_exists() {
    local bucket=$1
    gsutil ls -b gs://"$bucket" &> /dev/null
} 


# Função para criar o bucket no GCP
create_bucket() {
    if check_bucket_exists "$BUCKET_NAME"; then
        echo "Bucket $BUCKET_NAME já existe."
    else
        echo "Criando bucket $BUCKET_NAME..."
        gsutil mb -l "$REGION" gs://"$BUCKET_NAME"
    fi

    if check_bucket_exists "$BUCKET_NAME_TRIGGER"; then
        echo "BUCKET_NAME_TRIGGER $BUCKET_NAME_TRIGGER já existe."
    else
        echo "Criando BUCKET_NAME_TRIGGER $BUCKET_NAME_TRIGGER..."
        gsutil mb -l "$REGION" gs://"$BUCKET_NAME_TRIGGER"
    fi
}

# Função para verificar se uma API está habilitada
check_api_enabled() {
    local api=$1
    gcloud services list --enabled --filter="$api" --format="value(config.name)" | grep -q "$api"
}

# Função para verificar APIs necessárias
enable_apis() {
    local apis=("cloudfunctions.googleapis.com" "run.googleapis.com" "containerregistry.googleapis.com" "bigquery.googleapis.com")

    for api in "${apis[@]}"; do
        if check_api_enabled "$api"; then
            echo "API $api já está habilitada."
        else
            echo "Habilitando API $api..."
            gcloud services enable "$api"
        fi
    done
}

# Função para verificar se a conta de serviço já existe
check_service_account_exists() {
    gcloud iam service-accounts list --filter="email:$SERVICE_ACCOUNT_EMAIL" --format="value(email)" | grep -q "$SERVICE_ACCOUNT_EMAIL"
}

# Função para verificar e configurar a conta de serviço
verify_service_account() {
    if check_service_account_exists; then
        echo "Conta de serviço $SERVICE_ACCOUNT_EMAIL já existe."
    else
        echo "Erro: A conta de serviço $SERVICE_ACCOUNT_EMAIL não existe."
        exit 1
    fi

}

# Função para verificar o status dos recursos implantados
deploy_resources() {
    echo "Iniciando deploy dos recursos no GCP..."

    # Verificando se o script de deploy existe
    if [ ! -f "$SCRIPT_DIR/$DEPLOY_SCRIPT" ]; then
        echo "Erro: O script $DEPLOY_SCRIPT não foi encontrado no diretório deploy!"
        exit 1
    fi

    # Rodar o script de deploy
    bash "$SCRIPT_DIR/$DEPLOY_SCRIPT"


}

# Função para desinstalar os recursos
uninstall_resources() {
    echo "Iniciando desinstalação dos recursos no GCP..."

    # Verificando se o script de desinstalação existe
    if [ ! -f "$SCRIPT_DIR/$UNDEPLOY_SCRIPT" ]; then
        echo "Erro: O script $UNDEPLOY_SCRIPT não foi encontrado no diretório deploy!"
        exit 1
    fi

    # Rodar o script de desinstalação
    bash "$SCRIPT_DIR/$UNDEPLOY_SCRIPT"
    
}


# Executar instalação ou desinstalação com base na ação passada
case "$ACTION" in
    install)
        install_gcloud_sdk
        configure_gcp
        enable_apis
        verify_service_account
        create_bucket
        deploy_resources
        ;;
    uninstall)
        uninstall_resources
        ;;
    *)
        echo "Uso: $0 [install|uninstall]"
        exit 1
        ;;
esac

echo "Operação concluída com sucesso!"
