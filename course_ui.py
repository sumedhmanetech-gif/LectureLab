"""Course desk: bounded imports, focused reading and resumable generation."""
import json
import streamlit as st
from course import (parse_transcript, add_transcript, fetch_captions, playlist_links,
                    process_section, restore, export_markdown)
from helpers import friendly_error, youtube_id


def stamp(seconds):
    if seconds is None:
        return 'Untimed transcript'
    seconds = int(seconds)
    return f'{seconds//3600:02}:{seconds%3600//60:02}:{seconds%60:02}'


def show_course(client, language, level):
    st.markdown('<div class="lab-label">LECTURELAB / COURSE DESK</div>', unsafe_allow_html=True)
    st.title('Long lectures. Clear chapters.')
    st.write('Turn a coding marathon into a course you can actually study, one section at a time.')
    if 'course' not in st.session_state:
        st.session_state.course = {'version':1, 'language':language, 'level':level, 'videos':[], 'log':[]}
    course = st.session_state.course
    st.caption(f"{course['language']} · {course['level']} · Detailed notes + ELI5 + coding practice")
    with st.expander('Add lectures / resume a course', expanded=not course['videos']):
        source_tab, upload_tab, save_tab = st.tabs(['YouTube & playlists', 'Upload transcript', 'Restore / reset'])
        with source_tab:
            playlist = st.text_input('Playlist URL (optional)')
            if st.button('Read playlist order'):
                try:
                    with st.spinner('Reading playlist metadata…'):
                        st.session_state.course_links = playlist_links(playlist)
                except Exception:
                    st.error('Playlist unavailable. Paste video URLs below in lecture order.')
            links = st.text_area('Video URLs, one per line', key='course_links', height=130)
            st.caption('Import up to 5 lectures per click. Repeated clicks skip imported videos. If captions are blocked, use Upload transcript.')
            if st.button('Import next lectures', type='primary'):
                urls = [line.strip() for line in links.splitlines() if line.strip()]
                if not urls:
                    st.warning('Paste at least one video URL.')
                elif len(urls) > 200 or any(not youtube_id(url) for url in urls):
                    st.error('Use up to 200 valid YouTube video URLs.')
                else:
                    imported = {youtube_id(v['link']) for v in course['videos'] if v['link']}
                    pending = list(dict.fromkeys(url for url in urls if youtube_id(url) not in imported))[:5]
                    failures = []
                    added = 0
                    for i, link in enumerate(pending):
                        try:
                            with st.spinner(f'Importing lecture {i+1} of {len(pending)}…'):
                                cues = fetch_captions(link)
                                added += int(add_transcript(course, f'Lecture {len(course["videos"])+1} · {youtube_id(link)}', link, cues))
                        except Exception:
                            failures.append(link)
                    if failures:
                        st.warning('Captions unavailable for these lectures. Upload their subtitles instead:\n\n'+'\n\n'.join(failures))
                    st.success(f'{added} lectures added. {len(course["videos"])} in your course.')
        with upload_tab:
            st.caption('SRT/VTT keeps timestamps. Plain text works too, with no invented timestamps.')
            title = st.text_input('Lecture title', value='Coding lecture')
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
        with save_tab:
            checkpoint = st.file_uploader('Course checkpoint (.json)', type=['json'])
            if st.button('Restore checkpoint') and checkpoint:
                try:
                    if checkpoint.size > 25_000_000:
                        raise ValueError('Checkpoint exceeds 25 MB.')
                    st.session_state.course = restore(checkpoint.getvalue())
                except Exception:
                    st.error('Could not read this checkpoint. Use an unmodified LectureLab JSON export.')
                else:
                    st.rerun()
            if st.button('Start a new course'):
                del st.session_state.course
                for key in list(st.session_state):
                    if not key.startswith(('course_reader_', 'rename_')):
                        continue
                    st.session_state.pop(key, None)
                st.rerun()
    sections = [(v,s) for v in course['videos'] for s in v['sections']]
    if not sections:
        st.markdown('### Your course starts here')
        st.write('1. Import captions or upload a transcript.\n2. Build a few sections.\n3. Read, practise, and download your work.')
        st.info('Transcript mode reads speech. It cannot recover code visible only on screen. Coding examples are labelled illustrative.')
        return
    complete = sum(s['notes'] is not None for _,s in sections)
    a,b,c = st.columns(3)
    a.metric('Lectures', len(course['videos']))
    b.metric('Sections ready', f'{complete} / {len(sections)}')
    c.metric('Waiting', len(sections)-complete)
    st.progress(complete/len(sections))
    st.caption('Download a checkpoint before leaving: session progress is temporary. Transcript mode does not see on-screen code.')
    with st.container(border=True):
        st.subheader('Build your next sections')
        batch = st.select_slider('Sections this run', options=[1,3,5], value=1)
        st.caption('If a model is overloaded, one backup model is tried automatically. Completed sections are kept.')
        feedback = st.empty()
        if st.button('Continue building', type='primary', disabled=client is None or complete == len(sections)):
            pending = [(v,s) for v,s in sections if s['notes'] is None][:batch]
            live_progress = st.progress(0)
            for i, (video, section) in enumerate(pending):
                try:
                    with st.spinner(f'Writing {video["title"]} · {stamp(section["source"][0]["start"])}…'):
                        process_section(client, course, video, section)
                    feedback.success(f'Section {i+1} saved. You can read it below after this run.')
                    st.session_state.course_reader_video = next(j for j,v in enumerate(course['videos']) if v is video)
                    st.session_state[f'course_reader_section_{video["id"]}'] = next(j for j,s in enumerate(video['sections']) if s is section)
                except Exception as error:
                    section['error'] = friendly_error(error)
                    st.session_state.course_reader_video = next(j for j,v in enumerate(course['videos']) if v is video)
                    st.session_state[f'course_reader_section_{video["id"]}'] = next(j for j,s in enumerate(video['sections']) if s is section)
                    break
                live_progress.progress((i+1)/len(pending))
            st.rerun()
        if client is None:
            st.warning('Add GEMINI_API_KEY to enable generation. Import/export still works.')
    failures = [s for _,s in sections if s.get('error') and s['notes'] is None]
    if failures:
        st.error(f"{len(failures)} section(s) waiting after a failed request. {failures[0]['error']}")
    downloads, usage = st.columns([2,1])
    with downloads:
        st.download_button('Save resumable checkpoint', json.dumps(course, ensure_ascii=False), 'lecturelab-course.json', 'application/json')
        st.download_button('Download detailed notes', export_markdown(course), 'lecturelab-notes.md', 'text/markdown')
    with usage:
        with st.expander('Request activity'):
            if course['log']:
                st.dataframe([{k:row.get(k) for k in ('step','model','status','seconds')} for row in course['log'][-20:]], hide_index=True)
            else:
                st.caption('No AI requests in this session yet.')
    st.divider()
    left, right = st.columns([1,3])
    with left:
        st.subheader('Lecture flow')
        # Only mount one section's Markdown: large courses no longer render every note.
        vi = st.selectbox('Lecture', range(len(course['videos'])), format_func=lambda i:f'{i+1}. {course["videos"][i]["title"]}', key='course_reader_video')
        video = course['videos'][vi]
        si = st.selectbox('Section', range(len(video['sections'])), format_func=lambda i:f'{i+1} · {stamp(video["sections"][i]["source"][0]["start"])} · {"Ready" if video["sections"][i]["notes"] else "Pending"}', key=f'course_reader_section_{video["id"]}')
        new_title = st.text_input('Lecture name', value=video['title'], key=f'rename_{video["id"]}')
        if st.button('Save name') and new_title.strip():
            video['title'] = new_title.strip()
            st.rerun()
        if vi > 0 and st.button('Move lecture earlier'):
            course['videos'][vi-1], course['videos'][vi] = course['videos'][vi], course['videos'][vi-1]
            st.rerun()
    with right:
        section = video['sections'][si]
        st.subheader(f'Section {si+1} · {stamp(section["source"][0]["start"])}')
        if video['link']:
            start = section['source'][0]['start'] or 0
            st.link_button('Open this point in lecture ↗', f'https://www.youtube.com/watch?v={youtube_id(video["link"])}&t={int(start)}s')
        if section.get('error'):
            st.error(section['error'])
            st.caption('Continue building retries the first unfinished section. Your completed notes stay saved.')
        if section['notes']:
            if section.get('model'):
                st.caption(f'Generated with {section["model"]} · Check code and important details against the lecture.')
            st.markdown(section['notes'])
        else:
            st.info('This section is waiting. Continue building to generate detailed notes, ELI5 and practice.')
        with st.expander('Read source transcript'):
            st.text('\n'.join(f'{stamp(c["start"])}  {c["text"]}' for c in section['source']))
