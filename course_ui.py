"""Separate course workspace; existing short-video workflow remains available."""
import json
import streamlit as st
from course import (parse_transcript, add_transcript, fetch_captions, playlist_links,
                    process_section, restore, export_markdown)
from helpers import friendly_error, youtube_id


def show_course(client, language, level):
    st.title('Long lectures & coding courses')
    st.write('Build detailed notes section by section from a long lecture or an ordered playlist.')
    st.info('Transcript mode reads spoken content. On-screen code is not captured. Examples are labelled illustrative. Use Quick study for video-aware notes.')
    if 'course' not in st.session_state:
        st.session_state.course = {'version':1, 'language':language, 'level':level, 'videos':[], 'log':[]}
    course = st.session_state.course
    st.caption(f"Course settings: {course['language']} · {course['level']}. Start a new course to change them.")
    with st.expander('Resume a saved course / start fresh'):
        checkpoint = st.file_uploader('Course checkpoint (.json)', type=['json'])
        if st.button('Restore checkpoint') and checkpoint:
            try:
                if checkpoint.size > 25_000_000:
                    raise ValueError('Checkpoint exceeds 25 MB.')
                st.session_state.course = restore(checkpoint.getvalue())
                st.rerun()
            except Exception:
                st.error('Could not read this checkpoint. Use an unmodified LectureLab JSON export.')
        if st.button('Start a new course'):
            del st.session_state.course
            st.rerun()
    with st.expander('Add a lecture or playlist', expanded=not course['videos']):
        playlist = st.text_input('YouTube playlist URL (optional)')
        if st.button('Read playlist order'):
            try:
                with st.spinner('Reading playlist metadata…'):
                    st.session_state.course_links = playlist_links(playlist)
            except Exception:
                st.error('Playlist unavailable. Paste video URLs below in lecture order.')
        links = st.text_area('Video URLs, one per line (playlist order)', key='course_links')
        st.caption('Captions may be unavailable or blocked by YouTube. Upload SRT/VTT/TXT below as a fallback. No video download is used.')
        if st.button('Import captions'):
            urls = [line.strip() for line in links.splitlines() if line.strip()]
            if len(urls) > 200:
                st.error('Import at most 200 videos per course.')
            else:
                progress = st.progress(0)
                for i, link in enumerate(urls):
                    if any(v['link'] == link for v in course['videos']):
                        progress.progress((i+1)/len(urls))
                        continue
                    try:
                        cues = fetch_captions(link)
                        add_transcript(course, f'Lecture {len(course["videos"])+1} · {youtube_id(link)}', link, cues)
                    except Exception:
                        st.warning(f'Could not import lecture {i+1}. Upload its transcript instead.')
                    progress.progress((i+1)/len(urls))
                if urls:
                    st.success('Import finished. Successfully imported lectures are listed below.')
        title = st.text_input('Uploaded lecture title', value='Coding lecture')
        link = st.text_input('Source video URL (optional)', key='uploaded_source_url')
        upload = st.file_uploader('Transcript/subtitles', type=['txt','srt','vtt'])
        if st.button('Add uploaded transcript'):
            try:
                if not upload or upload.size > 10_000_000:
                    raise ValueError('Choose a transcript smaller than 10 MB.')
                if link and not youtube_id(link):
                    raise ValueError('Invalid source video URL.')
                added = add_transcript(course, title.strip() or 'Lecture', link, parse_transcript(upload.getvalue().decode('utf-8-sig')))
                st.success('Transcript added.' if added else 'This transcript is already in the course.')
            except Exception as error:
                st.error(str(error))
    sections = [(v,s) for v in course['videos'] for s in v['sections']]
    if not sections:
        st.write('Add a transcript to create your course outline. A 12-hour transcript is split automatically; no single request contains the whole lecture.')
        return
    complete = sum(s['notes'] is not None for _,s in sections)
    st.progress(complete/len(sections), text=f'{complete} / {len(sections)} sections ready')
    st.caption('Progress lives in this browser session. Download a checkpoint before leaving; cloud restarts can clear sessions. Processing runs while this session stays connected.')
    batch = st.select_slider('Sections to process this run', options=[1,3,5], value=1)
    if st.button('Continue building', type='primary', disabled=client is None or complete == len(sections)):
        for video, section in [(v,s) for v,s in sections if s['notes'] is None][:batch]:
            try:
                with st.spinner(f'Writing {video["title"]} · section {video["sections"].index(section)+1}…'):
                    process_section(client, course, video, section)
            except Exception as error:
                section['error'] = friendly_error(error)
                break
        st.rerun()
    if client is None:
        st.warning('Add GEMINI_API_KEY to enable generation. Import/export still works.')
    st.download_button('Save resumable checkpoint', json.dumps(course, ensure_ascii=False), 'lecturelab-course.json', 'application/json')
    st.download_button('Download detailed notes', export_markdown(course), 'lecturelab-notes.md', 'text/markdown')
    for number, video in enumerate(course['videos'],1):
        st.subheader(f'{number}. {video["title"]}')
        if number > 1 and st.button('Move lecture earlier', key=f'move_{number}'):
            course['videos'][number-2], course['videos'][number-1] = course['videos'][number-1], course['videos'][number-2]
            st.rerun()
        for i, section in enumerate(video['sections'],1):
            start = section['source'][0]['start']
            marker = f'{int(start)//3600:02}:{int(start)%3600//60:02}:{int(start)%60:02}' if start is not None else 'Time unavailable'
            status = 'Ready' if section['notes'] else 'Pending'
            with st.expander(f'{marker} · Section {i} · {status}'):
                if video['link'] and start is not None:
                    st.link_button('Open this point in lecture', video['link'].split('&')[0] + f'&t={int(start)}s')
                if section.get('error'):
                    st.error(section['error'])
                    st.caption('Continue building retries this section and keeps completed work.')
                if section['notes']:
                    st.markdown(section['notes'])
                else:
                    st.write(' '.join(c['text'] for c in section['source'])[:400]+'…')
