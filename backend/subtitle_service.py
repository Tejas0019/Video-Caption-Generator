def format_timestamp(seconds: float) -> str:
    """
    Converts seconds into SRT timestamp format: HH:MM:SS,mmm
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"

def generate_srt(segments_data) -> str:
    """
    Converts Whisper segments into SRT format (Standard).
    """
    if isinstance(segments_data, dict):
        segments = segments_data.get('segments', [])
    else:
        segments = segments_data

    srt_content = ""
    for i, segment in enumerate(segments, start=1):
        if isinstance(segment, dict):
            start = segment.get('start', 0)
            end = segment.get('end', 0)
            text = segment.get('text', '').strip()
        else:
            start = getattr(segment, 'start', 0)
            end = getattr(segment, 'end', 0)
            text = getattr(segment, 'text', '').strip()
            
        srt_content += f"{i}\n"
        srt_content += f"{format_timestamp(start)} --> {format_timestamp(end)}\n"
        srt_content += f"{text}\n\n"
        
    return srt_content

def generate_kinetic_srt(segments_data) -> str:
    """
    Converts Whisper word-level data into SRT format (One word per segment).
    """
    if not isinstance(segments_data, dict):
        return generate_srt(segments_data)
        
    words = segments_data.get('words', [])
    if not words:
        # Fallback to standard if no word data
        return generate_srt(segments_data)

    srt_content = ""
    for i, word_data in enumerate(words, start=1):
        if isinstance(word_data, dict):
            start = word_data.get('start', 0)
            end = word_data.get('end', 0)
            text = word_data.get('word', word_data.get('text', '')).strip()
        else:
            start = getattr(word_data, 'start', 0)
            end = getattr(word_data, 'end', 0)
            text = getattr(word_data, 'word', getattr(word_data, 'text', '')).strip()
            
        srt_content += f"{i}\n"
        srt_content += f"{format_timestamp(start)} --> {format_timestamp(end)}\n"
        srt_content += f"{text}\n\n"
        
    return srt_content
