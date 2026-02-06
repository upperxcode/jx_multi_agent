import re
import asyncio
import time
from enum import Enum
from typing import AsyncIterator, List, Optional, Callable
from src.core.utils.jx_logs import jx_log

class FilterState(Enum):
    DETECTING = 1
    WAIT_MID = 2
    EMITTING = 3
    PASSTHROUGH = 4

async def fim_stream_filter(
    stream: AsyncIterator[str], 
    suffix: Optional[str] = None, 
    prefix: Optional[str] = None,
    active: bool = True,
    remove_comments: bool = False
) -> AsyncIterator[str]:
    """
    Filtra meta-tokens de FIM e ecos do prompt com precisão.
    """
    if not active:
        # Quando inativo, apenas logamos se houver TRACE habilitado, mas geralmente apenas repassamos.
        async for chunk in stream:
            yield chunk
        return

    # jx_log.debug(f"🔍 [FIM Filter] Iniciando filtro (active={active})")

    # Tokens de Controle
    start_tokens = ["<|fim_middle|>", "<MID>", "<｜fim hole｜>", "<|fim_hole|>"]
    prefix_tokens = ["<|fim_prefix|>", "<PRE>", "<｜fim begin｜>", "<|fim_begin|>"]
    suffix_tokens = ["<|fim_suffix|>", "<SUF>", "<｜fim end｜>", "<|fim_end|>"]
    stop_tokens = [
        "<|file_separator|>", "<|endoftext|>", "<|EOT|>", "<|END|>",
        "<|end_of_sentence|>", "<|end_of_text|>", " <|file_separator|>", " <|endoftext|>",
        "[PREFIX]", "[SUFFIX]", "[prefix]", "[suffix]"
    ]
    
    if suffix:
        clean_suf = suffix.strip()
        if clean_suf:
            lines = [l for l in suffix.split('\n') if l.strip()]
            if lines and len(lines[0].strip()) > 3:
                anchor = lines[0]
                stop_tokens.append(anchor)
                if suffix.startswith('\n'):
                     stop_tokens.append('\n' + anchor)

    all_meta = start_tokens + prefix_tokens + suffix_tokens + stop_tokens + ["[PREFIX]", "[SUFFIX]", "[prefix]", "[suffix]"]
    
    # Prefix Lines para Eco
    prefix_lines = set()
    if prefix:
        for line in prefix.split('\n'):
            line_clean = line.strip()
            if len(line_clean) > 3: # Reduzido de 8 para 3 para pegar ecos curtos
                prefix_lines.add(line_clean)

    state = FilterState.DETECTING
    buffer = ""
    processed_count = 0
    has_emitted_real_code = False

    try:
        async for chunk in stream:
            # jx_log.debug(f"📥 [FIM Filter] Raw chunk: {repr(chunk)}")
            buffer += chunk
            processed_count += 1
            
            while True:
                # --- 1. STOP CHECK ---
                if state in [FilterState.EMITTING, FilterState.PASSTHROUGH]:
                    # Processa metalinks no início ANTES de qualquer decisão
                    if not has_emitted_real_code:
                        modified = False
                        for mt in all_meta:
                            if buffer.startswith(mt):
                                # jx_log.debug(f"✂️ [FIM Filter] Stripping leading meta: {repr(mt)}")
                                buffer = buffer[len(mt):].lstrip()
                                modified = True
                                break
                        if modified: continue

                    # Check for STOP signals
                    check_list = stop_tokens
                    if state == FilterState.EMITTING:
                        check_list = all_meta
                    
                    stop_idx = -1
                    for st in check_list:
                        idx = buffer.find(st)
                        if idx != -1:
                            if stop_idx == -1 or idx < stop_idx:
                                stop_idx = idx
                    
                    if stop_idx != -1:
                        final_emit = buffer[:stop_idx]
                        if has_emitted_real_code or (final_emit.strip() and not any(mt in final_emit for mt in all_meta)):
                            # jx_log.debug(f"📤 [FIM Filter] Stop token hit. Final yield: {repr(final_emit)}")
                            yield final_emit
                        return

                    # --- 1.1 FUZZY SUFFIX GUARD (Line-by-line) ---
                    if suffix and has_emitted_real_code:
                        clean_lines = [l.strip() for l in suffix.split('\n') if l.strip()]
                        if clean_lines:
                            anchor = clean_lines[0]
                            # Se o buffer termina em nova linha, podemos checar se a linha anterior era o anchor
                            # Ou se o buffer simplesmente CONTÉM o anchor (com qualquer indentação)
                            # Usamos regex para ignorar espaços no início da linha gerada
                            curr_lines = buffer.split('\n')
                            if len(curr_lines) > 1:
                                last_full_line = curr_lines[-2].strip()
                                if last_full_line == anchor:
                                    # jx_log.debug(f"📤 [FIM Filter] Suffix line anchor detected (Exact): {repr(anchor)}")
                                    # Yield tudo antes dessa linha
                                    yield "\n".join(curr_lines[:-2]) + ("\n" if len(curr_lines) > 2 else "")
                                    return
                            
                            # Check se o buffer contém o anchor isolado em uma linha
                            for line in curr_lines:
                                if line.strip() == anchor:
                                    # jx_log.debug(f"📤 [FIM Filter] Suffix line anchor found in buffer: {repr(anchor)}")
                                    idx = buffer.find(line)
                                    yield buffer[:idx]
                                    return

                # --- 2. GESTÃO DE ESTADOS ---
                if state == FilterState.DETECTING:
                    # Tenta achar MID primeiro
                    found_mid = False
                    for st in start_tokens:
                        if st in buffer:
                            idx = buffer.find(st)
                            buffer = buffer[idx + len(st):].lstrip()
                            state = FilterState.EMITTING
                            # jx_log.debug("🔄 [FIM Filter] State -> EMITTING (found MID)")
                            found_mid = True
                            break
                    if found_mid: continue

                    if any(pt in buffer for pt in prefix_tokens + suffix_tokens):
                        state = FilterState.WAIT_MID
                        # jx_log.debug("🔄 [FIM Filter] State -> WAIT_MID (found HEADER)")
                        continue

                    clean_b = buffer.lstrip()
                    if clean_b and not clean_b.startswith('<'):
                        state = FilterState.PASSTHROUGH
                        # jx_log.debug(f"🔄 [FIM Filter] State -> PASSTHROUGH (plain text detected)")
                        continue
                        
                    if len(buffer) > 256: 
                        state = FilterState.PASSTHROUGH
                        continue
                    break

                elif state == FilterState.WAIT_MID:
                    found_mid = False
                    for st in start_tokens:
                        if st in buffer:
                            idx = buffer.find(st)
                            buffer = buffer[idx + len(st):].lstrip()
                            state = FilterState.EMITTING
                            found_mid = True
                            break
                    if found_mid: continue

                    modified = False
                    for pt in prefix_tokens + suffix_tokens:
                         if pt in buffer:
                             buffer = buffer.replace(pt, "").lstrip()
                             modified = True
                    if modified: continue

                    if len(buffer) > 8192: 
                        state = FilterState.PASSTHROUGH
                    break

                elif state in [FilterState.EMITTING, FilterState.PASSTHROUGH]:
                    # --- FILTRO DE ECO E TAGS ---
                    if not has_emitted_real_code:
                        modified = False
                        
                        # Remove tags FIM que podem estar no buffer
                        for mt in all_meta:
                            if buffer.startswith(mt):
                                # jx_log.debug(f"✂️ [FIM Filter] Stripping meta: {repr(mt)}")
                                buffer = buffer[len(mt):].lstrip()
                                modified = True
                                break
                        if modified: continue

                        # Remove ecos de linha completa
                        if '\n' in buffer:
                            lines = buffer.split('\n')
                            candidate = lines[0].strip()
                            if candidate and any(candidate == pl for pl in prefix_lines):
                                # jx_log.debug(f"✂️ [FIM Filter] Stripping multi-line echo: {repr(candidate)}")
                                buffer = "\n".join(lines[1:])
                                modified = True
                                continue
                        
                        # Se ainda não emitiu, mas o buffer parece ser um eco parcial de uma linha do prefixo, AGUARDAMOS
                        b_strip = buffer.strip()
                        if b_strip:
                            is_partial_echo = False
                            for pl in prefix_lines:
                                if pl.startswith(b_strip):
                                    is_partial_echo = True
                                    break
                            
                            if is_partial_echo:
                                # Se é um eco parcial, não emitimos nem marcamos. 
                                # Break para pegar o próximo chunk (provavelmente um \n que confirmará o eco)
                                # jx_log.debug(f"🕵️ [FIM Filter] Detected partial echo: {repr(b_strip)}. Waiting...")
                                break

                        # Se chegou aqui e não é eco parcial nem meta, ENTÃO é código real
                        if buffer.strip() and not any(mt in buffer for mt in all_meta):
                            # Se habilitado a remoção de comentários, e o primeiro bocado parece um comentário literal de conversa
                            if remove_comments:
                                # Se a primeira linha é inteiramente um comentário, limpamos e continuamos esperando
                                b_strip = buffer.lstrip()
                                comment_starters = ['#', '//', '--', '%', ';', '/*', '<!--']
                                if any(b_strip.startswith(cs) for cs in comment_starters):
                                    if '\n' in buffer:
                                        lines = buffer.split('\n')
                                        # jx_log.debug(f"✂️ [FIM Filter] Stripping leading comment line: {repr(lines[0])}")
                                        buffer = "\n".join(lines[1:])
                                        continue
                                    else:
                                        # Ainda não temos o \n, esperamos para ver se a linha toda é comentário
                                        break
                                        
                            # jx_log.debug(f"🚀 [FIM Filter] Real code detected: {repr(buffer[:20])}")
                            has_emitted_real_code = True

                    # --- REPETITION GUARD E STREAMING ---
                    if has_emitted_real_code:
                        if buffer.count('\n') > 3:
                            buffer = re.sub(r'\n{3,}', '\n\n', buffer)
                        
                        if buffer.count(' ') > 32:
                            buffer = re.sub(r' {20,}', '    ', buffer)

                        if len(buffer) > 64:
                            to_emit = buffer[:-32]
                            buffer = buffer[-32:]
                            
                            # 💡 Aplicar remoção de comentários se habilitado
                            if remove_comments:
                                from src.core.utils.language_utils import remove_code_comments
                                to_emit = remove_code_comments(to_emit)
                                
                            if to_emit:
                                yield to_emit
                    break

        if buffer:
            buffer = re.sub(r'\n{3,}', '\n\n', buffer)
            clean = buffer
            for mt in all_meta: clean = clean.replace(mt, "")
            
            # 💡 Ajuste final para tags que possam ter sobrado
            if remove_comments:
                from src.core.utils.language_utils import remove_code_comments
                clean = remove_code_comments(clean)
                
            if not has_emitted_real_code:
                 # Check final buffer against ALL prefix lines combined or individual
                 lines = [l.strip() for l in clean.split('\n') if l.strip()]
                 filtered_lines = [l for l in lines if l not in prefix_lines]
                 if not filtered_lines:
                     clean = ""
                 else:
                     clean = "\n".join(filtered_lines)

            if clean: 
                yield clean
            else:
                jx_log.debug(f"⚠️ [FIM Filter] Final clean result was empty")
                
    except (GeneratorExit, asyncio.CancelledError):
        return
    except Exception:
        raise

async def stop_after_max_processing_time(
    stream: AsyncIterator[str],
    max_ms: float,
    on_stop: Optional[Callable] = None
) -> AsyncIterator[str]:
    """
    Interrompe a geração se o tempo de processamento exceder o limite.
    Inspirado no padrão Continue (TS).
    """
    start_time = time.time() * 1000
    try:
        async for chunk in stream:
            elapsed = (time.time() * 1000) - start_time
            if elapsed > max_ms:
                jx_log.warn(f"⏱️ [Filter] Max processing time reached ({max_ms}ms). Stopping.")
                if on_stop:
                    if asyncio.iscoroutinefunction(on_stop):
                        await on_stop()
                    else:
                        on_stop()
                return # Interrompe o stream
            yield chunk
    except (GeneratorExit, asyncio.CancelledError):
        return
