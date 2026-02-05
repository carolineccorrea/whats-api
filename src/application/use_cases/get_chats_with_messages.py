"""
Use Case: Buscar Chats com Mensagens Paginadas
Responsabilidade: Orquestrar busca de chats com últimas mensagens de forma otimizada
Lógica de Negócio:
- Paginar chats eficientemente
- Enriquecer com últimas mensagens
- Extrair última mensagem recebida (campo businessLogic)
- Aplicar critérios de ordenação
"""
import asyncio
from typing import Dict, Any, Optional, List
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.logger import get_logger

logger = get_logger("get_chats_with_messages_usecase")


class GetChatsWithMessagesUseCase:
    """Busca chats com mensagens de forma paginada e otimizada."""
    
    def __init__(self, whatsapp_service: IWhatsAppService):
        self.whatsapp_service = whatsapp_service
    
    async def _fetch_contact_names(
        self, 
        session: str, 
        chat_ids: List[str]
    ) -> Dict[str, str]:
        """
        Busca nomes reais de contatos em PARALELO para máxima eficiência.
        
        Lógica:
        - Converte IDs do formato @s.whatsapp.net → @c.us (necessário para API)
        - Faz múltiplas requisições simultaneamente (1 round-trip de rede)
        - Trata erros individuais sem falhar a operação inteira
        - Fallback para nome atual do chat se não conseguir buscar
        
        Args:
            session: Sessão do WAHA
            chat_ids: Lista de IDs de chat para buscar contatos
            
        Returns:
            Dict mapeando chat_id → nome real (ou None se erro)
        """
        if not chat_ids:
            return {}
        
        logger.debug(f"🔄 Buscando {len(chat_ids)} contatos em paralelo...")
        
        # Criar tasks para todas as requisições
        tasks = [
            self.whatsapp_service.get_contact(session, self._normalize_contact_id(chat_id))
            for chat_id in chat_ids
        ]
        
        # Executar tudo simultaneamente
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Mapear responses para nomes
        contact_map = {}
        for chat_id, response in zip(chat_ids, responses):
            try:
                if isinstance(response, Exception):
                    logger.debug(f"⚠️  Erro ao buscar contato {chat_id}: {response}")
                    contact_map[chat_id] = None
                elif isinstance(response, dict):
                    # Prioridade: name > pushname > None
                    name = response.get("name") or response.get("pushname")
                    contact_map[chat_id] = name
                else:
                    contact_map[chat_id] = None
            except Exception as e:
                logger.debug(f"⚠️  Erro ao processar contato {chat_id}: {e}")
                contact_map[chat_id] = None
        
        logger.debug(f"✅ {sum(1 for v in contact_map.values() if v)} contatos com nomes reais")
        return contact_map
    
    def _normalize_contact_id(self, chat_id: str) -> str:
        """
        Normaliza ID do chat para formato esperado pela API WAHA.
        
        Conversão:
        - 5521990760676@s.whatsapp.net → 5521990760676@c.us (contato individual)
        - 120363341156937299@g.us → sem mudança (grupo)
        - 192268556357638@lid → sem mudança (lead/ID alternativo)
        
        Args:
            chat_id: ID original do chat
            
        Returns:
            ID normalizado para requisição WAHA
        """
        if "@s.whatsapp.net" in chat_id:
            normalized = chat_id.replace("@s.whatsapp.net", "@c.us")
            logger.debug(f"🔄 Normalizando contato: {chat_id} → {normalized}")
            return normalized
        return chat_id
    
    def _extract_last_received_message(self, messages: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Extrai a última mensagem recebida (não enviada por você) de uma lista de mensagens.
        
        Lógica de Negócio:
        - Itera de trás para frente nas mensagens (mais recentes primeiro)
        - Procura pela primeira mensagem onde `fromMe == False`
        - Retorna None se nenhuma mensagem recebida foi encontrada
        
        Args:
            messages: Lista de mensagens do chat
            
        Returns:
            Dict com a última mensagem recebida ou None
        """
        if not messages or not isinstance(messages, list):
            return None
        
        # Iterar de trás para frente (mensagens mais recentes)
        for message in reversed(messages):
            if isinstance(message, dict) and not message.get("fromMe", False):
                return self._clean_message(message)
        
        return None
    
    def _clean_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Remove campos desnecessários/internos da mensagem para resposta limpa.
        
        Campos mantidos:
        - id, timestamp, from, fromMe, source
        - body, hasMedia, media (informações essenciais)
        - ack, ackName (status de entrega)
        
        Campos removidos:
        - _data (implementação interna do protocolo)
        - location, vCards, replyTo (sempre vazios)
        - mediaKeyTimestamp, messageSecret, originalSelfAuthorUserJidString (protocolares)
        - status, messageC2STimestamp, isMentionedInStatus (internos)
        - userReceipt, reportingTokenInfo (internos)
        """
        clean = {
            "id": message.get("id"),
            "timestamp": message.get("timestamp"),
            "from": message.get("from"),
            "fromMe": message.get("fromMe"),
            "source": message.get("source"),
            "body": message.get("body"),
            "hasMedia": message.get("hasMedia"),
        }
        
        # Incluir media apenas se existir e não tiver erro
        media = message.get("media")
        if media and isinstance(media, dict) and "error" not in media:
            clean["media"] = {
                "url": media.get("url"),
                "filename": media.get("filename"),
                "mimetype": media.get("mimetype"),
            }
        elif message.get("hasMedia"):
            clean["media"] = None  # Media não disponível
        
        # Incluir ack apenas se houver
        if message.get("ack") is not None:
            clean["ack"] = {
                "status": message.get("ack"),
                "statusName": message.get("ackName", "UNKNOWN"),
            }
        
        return clean
    
    def _enrich_chat_data(
        self, 
        chat_data: Dict[str, Any], 
        messages: List[Dict[str, Any]],
        contact_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Enriquece os dados do chat com informações derivadas das mensagens.
        
        Lógica de Negócio:
        - Extrai última mensagem recebida
        - Conta mensagens recebidas vs enviadas
        - Remove campos internos/protocolo das mensagens (limpeza)
        - Enriquece com nome real do contato se disponível
        
        Args:
            chat_data: Dados do chat
            messages: Lista de mensagens
            contact_name: Nome real do contato (opcional)
            
        Returns:
            Dict enriquecido com campos derivados e mensagens limpas
        """
        # Limpar todas as mensagens antes de retornar
        clean_messages = [self._clean_message(msg) for msg in messages]
        
        # Atualizar nome do chat se conseguiu nome real
        if contact_name and contact_name != "Unknown":
            chat_data["name"] = contact_name
        
        result = {
            "chat": chat_data,
            "lastMessages": clean_messages,
            "lastReceivedMessage": self._extract_last_received_message(messages),
            "messageStats": {
                "total": len(messages),
                "receivedCount": sum(1 for m in messages if isinstance(m, dict) and not m.get("fromMe", False)),
                "sentCount": sum(1 for m in messages if isinstance(m, dict) and m.get("fromMe", False))
            }
        }
        
        logger.debug(f"✅ Chat {chat_data.get('id')} enriquecido: {result['messageStats']['total']} msgs, última recebida: {result['lastReceivedMessage'] is not None}")
        
        return result
    
    async def execute(
        self,
        session: str = "default",
        page: int = 0,
        page_size: int = 20,
        sort_by: str = "smart",
        order: str = "desc",
        message_count: int = 5
    ) -> Dict[str, Any]:
        """
        Busca chats com últimas mensagens de forma paginada.
        
        Fluxo de Negócio:
        1. Valida parâmetros de entrada
        2. Busca chats brutos do serviço
        3. Aplica paginação
        4. Busca mensagens em paralelo para cada chat
        5. Enriquece dados com lógica de negócio (lastReceivedMessage, stats)
        6. Retorna com informações de paginação
        
        Args:
            session: Nome da sessão (padrão: "default")
            page: Número da página (0-based, padrão: 0)
            page_size: Quantidade de chats por página (1-100, padrão: 20)
            sort_by: Critério de ordenação (smart, timestamp, unread, name, pinned)
            order: Direção de ordenação (asc/desc)
            message_count: Quantidade de mensagens por chat (1-50, padrão: 5)
            
        Returns:
            Dict contendo:
            - status: "success" ou "error"
            - data: Lista de chats com mensagens enriquecidas
            - error: Mensagem de erro (se status=="error")
            - error_type: Tipo de erro (se status=="error")
            - suggestion: Sugestão para resolver erro (opcional)
            - pagination: Info de paginação
            - sort_by: Critério usado
            - order: Ordem usada
            
        Example Response:
            {
                "status": "success",
                "data": [
                    {
                        "chat": {...},
                        "lastMessages": [...],
                        "lastReceivedMessage": {...},
                        "messageStats": {
                            "total": 5,
                            "receivedCount": 2,
                            "sentCount": 3
                        }
                    }
                ],
                "pagination": {
                    "page": 0,
                    "page_size": 20,
                    "total_chats": 150,
                    "total_pages": 8,
                    "has_next": True,
                    "has_previous": False,
                    "message_count_per_chat": 5
                },
                "sort_by": "smart",
                "order": "desc"
            }
        """
        logger.info(f"🔍 Iniciando GetChatsWithMessagesUseCase")
        logger.info(f"   Session: {session}")
        logger.info(f"   Paginação: página {page}, {page_size} chats/página")
        logger.info(f"   Sort: {sort_by} ({order})")
        logger.info(f"   Mensagens: {message_count} últimas por chat")
        
        try:
            # 1. Buscar dados brutos do serviço
            result = await self.whatsapp_service.get_chats_with_messages(
                session=session,
                page=page,
                page_size=page_size,
                sort_by=sort_by,
                order=order,
                message_count=message_count
            )
            
            # 2. Se sucesso, enriquecer dados com lógica de negócio
            if result.get("status") == "success":
                data_items = result.get("data", [])
                
                # 2a. Extrair IDs de chat para busca paralela de contatos
                chat_ids = [item.get("chat", {}).get("id") for item in data_items if item.get("chat")]
                
                # 2b. Buscar TODOS os nomes em paralelo (máxima eficiência)
                contact_names = await self._fetch_contact_names(session, chat_ids)
                
                # 2c. Enriquecer cada chat com seu nome real
                enriched_data = []
                for item in data_items:
                    chat_data = item.get("chat")
                    messages = item.get("lastMessages", [])
                    chat_id = chat_data.get("id") if chat_data else None
                    
                    # Buscar nome real do contato
                    contact_name = contact_names.get(chat_id) if chat_id else None
                    
                    # Aplicar lógica de negócio para enriquecer o chat
                    enriched_item = self._enrich_chat_data(chat_data, messages, contact_name)
                    enriched_data.append(enriched_item)
                
                result["data"] = enriched_data
                
                total_chats = result.get("pagination", {}).get("total_chats", 0)
                data_count = len(enriched_data)
                chats_with_received = sum(1 for item in enriched_data if item.get("lastReceivedMessage"))
                chats_with_names = sum(1 for item in enriched_data if item.get("chat", {}).get("name") != "Unknown")
                
                logger.info(f"✅ GetChatsWithMessagesUseCase retornou {data_count} chats (total: {total_chats})")
                logger.info(f"   {chats_with_received} chats com mensagens recebidas")
                logger.info(f"   {chats_with_names} chats com nomes reais")
            else:
                error = result.get("error", "Unknown error")
                logger.warning(f"⚠️ GetChatsWithMessagesUseCase retornou erro: {error}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Erro em GetChatsWithMessagesUseCase: {str(e)}", exc_info=True)
            raise
