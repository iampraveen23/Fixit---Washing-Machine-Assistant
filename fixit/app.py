import streamlit as st
from fixit import answer, load_manual

st.set_page_config(page_title="Fixit", page_icon="🧺")
st.title("🧺 Fixit")
st.caption("Washing machine help that answers only from the manual and shows its source.")

language = st.radio("Reply in", ["English", "Hindi"], horizontal=True)
problem = st.text_area("What's wrong?", placeholder="e.g. Machine shows E3 and the water won't drain")
photo = st.file_uploader("Optional: photo of the display", type=["jpg", "jpeg", "png"])

if st.button("Find the fix", type="primary"):
    if len(problem.strip()) < 4 and not photo:
        st.warning("Please describe the problem or upload a photo.")
    else:
        with st.spinner("Checking the manual..."):
            try:
                r = answer(
                    problem or "Read the error code in the photo and tell me the fix.",
                    load_manual(), language,
                    image_bytes=photo.getvalue() if photo else None,
                    image_type=photo.type if photo else "image/jpeg",
                )
            except Exception as e:  
                st.error(f"Something went wrong: {e}")
                st.stop()
        if not r.get("found"):
            st.warning("I can't find this in the manual, so I won't guess. Please call a service technician.")
            if r.get("note"):
                st.caption(r["note"])
        else:
            st.success("Source verified in the manual")
            st.info(f"“{r['quote']}”")
            st.subheader(r["cause"])
            for i, s in enumerate(r.get("steps", []), 1):
                st.write(f"{i}. {s}")
            if r.get("safety"):
                st.warning(f"⚠ {r['safety']}")
            if r.get("call_technician"):
                st.error("Call a service technician for this one.")
