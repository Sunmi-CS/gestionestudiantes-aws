import json
import boto3
from boto3.dynamodb.conditions import Key

# Inicializar el cliente de DynamoDB
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('EstudiantesEvento')

def lambda_handler(event, context):
    # Imprimir el evento recibido para auditoría en CloudWatch Logs
    print("Evento recibido: ", json.dumps(event))
    
    # Extraer el método HTTP y la ruta del contexto de API Gateway
    http_method = event.get('httpMethod') or event.get('requestContext', {}).get('http', {}).get('method')
    path_parameters = event.get('pathParameters') or {}
    student_id = path_parameters.get('id') if path_parameters else None

    # Configuración de cabeceras estándar para respuestas JSON
    headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*" # Habilita CORS por si se conecta un frontend
    }

    try:
        # 1. REGISTRAR ESTUDIANTE (POST /estudiantes)
        if http_method == 'POST':
            body = json.loads(event.get('body', '{}'))
            
            # Guardar el item en DynamoDB
            table.put_item(Item=body)
            
            return {
                'statusCode': 200,
                'headers': headers,
                'body': json.dumps({
                    "mensaje": "Estudiante registrado correctamente",
                    "id": body.get('id')
                })
            }

        # 2. LISTAR O CONSULTAR ESTUDIANTE (GET /estudiantes o GET /estudiantes/{id})
        elif http_method == 'GET':
            if student_id:
                # Consultar un estudiante específico por ID
                response = table.get_item(Key={'id': student_id})
                if 'Item' in response:
                    return {
                        'statusCode': 200,
                        'headers': headers,
                        'body': json.dumps(response['Item'])
                    }
                else:
                    return {
                        'statusCode': 404,
                        'headers': headers,
                        'body': json.dumps({"mensaje": "No se encontró el estudiante solicitado"})
                    }
            else:
                # Listar todos los estudiantes
                response = table.scan()
                return {
                    'statusCode': 200,
                    'headers': headers,
                    'body': json.dumps(response.get('Items', []))
                }

        # 3. ELIMINAR ESTUDIANTE (DELETE /estudiantes/{id})
        elif http_method == 'DELETE':
            if not student_id:
                return {
                    'statusCode': 400,
                    'headers': headers,
                    'body': json.dumps({"mensaje": "Falta el ID del estudiante"})
                }
            
            # Verificar si existe antes de eliminar (para cumplir lógica de negocio limpia)
            exist_check = table.get_item(Key={'id': student_id})
            if 'Item' not in exist_check:
                return {
                    'statusCode': 404,
                    'headers': headers,
                    'body': json.dumps({"mensaje": "No se encontró el estudiante solicitado"})
                }
                
            table.delete_item(Key={'id': student_id})
            return {
                'statusCode': 200,
                'headers': headers,
                'body': json.dumps({"mensaje": f"Estudiante con ID {student_id} eliminado correctamente"})
            }

        # Método HTTP no soportado
        return {
            'statusCode': 400,
            'headers': headers,
            'body': json.dumps({"mensaje": f"Método {http_method} no soportado"})
        }

    except Exception as e:
        print("Error interno: ", str(e))
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({"mensaje": "Error interno del servidor", "error": str(e)})
        }