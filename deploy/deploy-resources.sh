#!/bin/bash

# Script para deploy de recursos no GCP


###########################################################################

# Definindo o caminho para o arquivo de configuração
CONFIG_FILE="$(dirname "$0")/config.json"

# Verificar se o arquivo de configuração existe
if [ ! -f "$CONFIG_FILE" ]; then
    echo "Erro: Arquivo config.json não encontrado!"
    exit 1
fi

# Carregando variáveis do arquivo JSON
GCP_PROJECT=$(jq -r '.GCP_PROJECT' "$CONFIG_FILE")
SERVICE_ACCOUNT=$(jq -r '.SERVICE_ACCOUNT' "$CONFIG_FILE")
REGION=$(jq -r '.REGION' "$CONFIG_FILE")
FUNCTION_NAME_1=$(jq -r '.FUNCTION_NAME_1' "$CONFIG_FILE")
BUCKET_NAME=$(jq -r '.BUCKET_NAME' "$CONFIG_FILE")
FUNCTION_NAME_2=$(jq -r '.FUNCTION_NAME_2' "$CONFIG_FILE")
BUCKET_NAME_TRIGGER=$(jq -r '.BUCKET_NAME_TRIGGER' "$CONFIG_FILE")
DESTINATION_BUCKET=$(jq -r '.DESTINATION_BUCKET' "$CONFIG_FILE")
CALLBACK_NAME=$(jq -r '.CALLBACK_NAME' "$CONFIG_FILE")
TABLE_STATUS=$(jq -r '.TABLE_STATUS' "$CONFIG_FILE")
WRITE_MODE=$(jq -r '.WRITE_MODE' "$CONFIG_FILE")
JOIN_DATASET=$(jq -r '.JOIN_DATASET' "$CONFIG_FILE")
IMAGE_NAME=$(jq -r '.IMAGE_NAME' "$CONFIG_FILE")
SERVICE_ACCOUNT_EMAIL="$SERVICE_ACCOUNT@$GCP_PROJECT.iam.gserviceaccount.com"

# Verificando se as variáveis foram carregadas corretamente
if [ -z "$GCP_PROJECT" ] || [ -z "$SERVICE_ACCOUNT" ] || [ -z "$REGION" ] || [ -z "$FUNCTION_NAME_1" ] || [ -z "$FUNCTION_NAME_2" ] || [ -z "$IMAGE_NAME" ]; then
    echo "Erro: Variáveis de configuração não foram carregadas corretamente!"
    exit 1
fi

###########################################################################

# Definindo o arquivo de log
LOG_FILE="deploy_logs/deployment_log_$(date +%Y%m%d_%H%M%S).log"

# Diretórios dos projetos
BASE_DIR=$(dirname "$0")
echo $BASE_DIR
FUNCTION1_DIR="$BASE_DIR/../cloud-functions/join-csv"
FUNCTION2_DIR="./../join-to-bq"
CALLBACK_DIR="./../callback"
CLOUD_RUN_DIR="./../../cloud-run"


# Função para verificar o status do último comando executado
check_status() {
  if [ $? -eq 0 ]; then
    echo "Success: $1" | tee -a $LOG_FILE
    return 0
  else
    echo "Failed: $1" | tee -a $LOG_FILE
    return 1
  fi
}

# Função para verificar se uma função Cloud Function existe
function_exists() {
  local function_name=$1
  gcloud functions describe "$function_name" --region "$REGION" &> /dev/null
}

# Função para verificar se um serviço Cloud Run existe
service_exists() {
  local service_name=$1
  gcloud run services describe "$service_name" --region "$REGION" &> /dev/null
}

# Função para verificar se uma imagem Docker existe no Container Registry
image_exists() {
  local image_name=$1
  gcloud container images describe "gcr.io/$GCP_PROJECT/$image_name" &> /dev/null
}

# Redirecionando saída padrão e erros para o arquivo de log
exec > >(tee -a $LOG_FILE) 2>&1

# Início do deploy

# Deploy da primeira função no Cloud Functions
cd $FUNCTION1_DIR
check_status "Navegando para $FUNCTION1_DIR"
gcloud functions deploy $FUNCTION_NAME_1 \
  --entry-point list_concate \
  --runtime python39 \
  --trigger-http \
  --timeout 540 \
  --max-instances 500 \
  --memory 4096M \
  --cpu 1 \
  --service-account $SERVICE_ACCOUNT_EMAIL \
  --region $REGION \
  --gen2 \
  --allow-unauthenticated   
check_status "Deploy da função join_csvs_function"
STATUS_1=$?

# Deploy da segunda função no Cloud Functions
cd $FUNCTION2_DIR
check_status "Navegando para $FUNCTION2_DIR"
gcloud functions deploy $FUNCTION_NAME_2 \
  --entry-point move_file_after_bq_load \
  --runtime python39 \
  --timeout 540  \
  --max-instances 500 \
  --memory 2048M \
  --cpu 1 \
  --service-account $SERVICE_ACCOUNT_EMAIL \
  --set-env-vars GCP_PRO=$GCP_PROJECT,DATASET=$JOIN_DATASET,DESTINATION_BUCKET=$DESTINATION_BUCKET \
  --region $REGION \
  --trigger-event google.storage.object.finalize \
  --trigger-resource $BUCKET_NAME_TRIGGER \
  --allow-unauthenticated \
  --gen2
check_status "Deploy da função job_to_bq_function"
STATUS_2=$?

# Deploy da função de callback no Cloud Functions
cd $CALLBACK_DIR
check_status "Navegando para $CALLBACK_DIR"
gcloud functions deploy $CALLBACK_NAME \
  --entry-point callback_DSP \
  --runtime python39 \
  --trigger-http \
  --timeout 540 \
  --max-instances 500 \
  --memory 2048M \
  --cpu 1 \
  --set-env-vars GCP_PRO=$GCP_PROJECT,DATASET=$JOIN_DATASET,TABLE_STATUS=$TABLE_STATUS,WRITE_MODE=$WRITE_MODE \
  --service-account $SERVICE_ACCOUNT_EMAIL \
  --region $REGION \
  --allow-unauthenticated \
  --gen2
check_status "Deploy da função callback_DSP"
STATUS_3=$?

# Build da imagem Docker e envio para o Container Registry
cd $CLOUD_RUN_DIR
check_status "Navegando para $CLOUD_RUN_DIR"

IMAGE_TAG="gcr.io/$GCP_PROJECT/$IMAGE_NAME"
gcloud builds submit --tag $IMAGE_TAG .
check_status "Build da imagem Docker $IMAGE_TAG"
STATUS_4=$?

# Deploy do serviço no Cloud Run
gcloud run deploy $IMAGE_NAME \
  --image $IMAGE_TAG \
  --platform managed \
  --region $REGION \
  --service-account $SERVICE_ACCOUNT_EMAIL \
  --allow-unauthenticated
check_status "Deploy do serviço Cloud Run $IMAGE_NAME"
STATUS_5=$?

###########################################################################
# Verificar se os recursos foram implantados corretamente
echo "###########################################################################"
echo "Verificando se os recursos foram implantados corretamente..."
# Verificar se as funções Cloud Functions foram implantadas
echo "---------------------------------------------------------------------------"
echo "Verificando se as funções Cloud Functions foram implantadas..."
if [ $STATUS_1 -eq 0 ]; then
  if function_exists "$FUNCTION_NAME_1"; then
    echo "Função Cloud Function $FUNCTION_NAME_1 implantada com sucesso."
  else
    echo "Erro: Função Cloud Function $FUNCTION_NAME_1 não encontrada após o deploy."
  fi
else
  echo "Erro: Deploy da função Cloud Function $FUNCTION_NAME_1 falhou."
fi

if [ $STATUS_2 -eq 0 ]; then
  if function_exists "$FUNCTION_NAME_2"; then
    echo "Função Cloud Function $FUNCTION_NAME_2 implantada com sucesso."
  else
    echo "Erro: Função Cloud Function $FUNCTION_NAME_2 não encontrada após o deploy."
  fi
else
  echo "Erro: Deploy da função Cloud Function $FUNCTION_NAME_2 falhou."
fi

if [ $STATUS_3 -eq 0 ]; then
  if function_exists "$CALLBACK_NAME"; then
    echo "Função Cloud Function $CALLBACK_NAME implantada com sucesso."
  else
    echo "Erro: Função Cloud Function $CALLBACK_NAME não encontrada após o deploy."
  fi
else
  echo "Erro: Deploy da função Cloud Function $CALLBACK_NAME falhou."
fi
echo "---------------------------------------------------------------------------"

# Verificar se o serviço Cloud Run foi implantado
echo "Verificando se o serviço Cloud Run foi implantado..."
if [ $STATUS_4 -eq 0 ]; then
  if service_exists "$IMAGE_NAME"; then
    echo "Serviço Cloud Run $IMAGE_NAME implantado com sucesso."
  else
    echo "Erro: Serviço Cloud Run $IMAGE_NAME não encontrado após o deploy."
  fi
else
  echo "Erro: Deploy do serviço Cloud Run falhou."
fi
echo "---------------------------------------------------------------------------"
# Verificar se a imagem Docker foi enviada para o Container Registry
echo "Verificando se a imagem Docker foi enviada para o Container Registry..."
if [ $STATUS_5 -eq 0 ]; then
  if image_exists "$IMAGE_NAME"; then
    echo "Imagem Docker $IMAGE_NAME enviada com sucesso para o Container Registry."
  else
    echo "Erro: Imagem Docker $IMAGE_NAME não encontrada no Container Registry após o deploy."
  fi
else
  echo "Erro: Build da imagem Docker falhou."
fi
echo "---------------------------------------------------------------------------"
echo "Deploy concluído!"
echo "###########################################################################"
