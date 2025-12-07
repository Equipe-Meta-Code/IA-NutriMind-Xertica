import asyncio
import random
import time

MAX_RETRIES = 5
BASE_DELAY = 0.8  

async def run_with_retry(runner, user_id, session_id, new_message):
    """
    Executa runner.run_async com retry automático e silencioso.
    Caso o modelo falhe por timeout, rate limit ou erro interno,
    tenta novamente até MAX_RETRIES vezes.
    """
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            async for event in runner.run_async(
                user_id=user_id,
                session_id=session_id,
                new_message=new_message
            ):
                yield event
            return  # sucesso - encerra retries imediatamente

        except Exception as e:
            last_error = e
            print(f"[RETRY] Erro na tentativa {attempt}/{MAX_RETRIES}: {e}")

            if attempt == MAX_RETRIES:
                print("[RETRY] Limite máximo atingido. Retornando erro final.")
                raise e

            # backoff exponencial aleatório - evita sobrecarregar o modelo
            delay = BASE_DELAY * (2 ** (attempt - 1))
            delay = delay + random.uniform(0, 0.4)

            print(f"[RETRY] Aguardando {delay:.2f}s antes da nova tentativa...")
            await asyncio.sleep(delay)

    # se chegar aqui, joga último erro
    raise last_error
