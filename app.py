import streamlit as st
import pytesseract
from PIL import Image
from docx import Document
from io import BytesIO
from supabase import create_client
import uuid

st.set_page_config(
    page_title="JPG to Word Converter",
    page_icon="📄"
)

# Connect to Supabase
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

# Create unique session ID
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "already_counted" not in st.session_state:
    st.session_state.already_counted = False

st.title("JPG to Word Converter")
st.write("Convert JPG images into editable Word documents.")

uploaded_file = st.file_uploader(
    "Upload your JPG image",
    type=["jpg", "jpeg", "png"]
)

if uploaded_file is not None:

    image = Image.open(uploaded_file)

    st.image(image, caption="Uploaded Image",
             use_container_width=True)

    if st.button("Convert to Word"):

        try:
            with st.spinner("Extracting text..."):

                extracted_text = pytesseract.image_to_string(image)

                doc = Document()
                doc.add_heading("Converted Content", level=1)
                doc.add_paragraph(extracted_text)

                output = BytesIO()
                doc.save(output)
                output.seek(0)

            # Count successful user in Supabase
            if not st.session_state.already_counted:

                supabase.table("successful_users").upsert(
                    {
                        "session_id": st.session_state.session_id
                    },
                    on_conflict="session_id",
                    ignore_duplicates=True
                ).execute()

                st.session_state.already_counted = True

            st.success("Conversion completed!")

            st.download_button(
                label="Download Word Document",
                data=output,
                file_name="converted_document.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )

        except Exception as e:
            st.error("Conversion failed. Please try again.")
            st.error(str(e))

# Display total successful users
try:
    result = supabase.table("successful_users").select(
        "session_id", count="exact", head=True
    ).execute()

    total_users = result.count or 0

    st.divider()

    st.metric(
        "People Who Successfully Used This Converter",
        total_users
    )

except Exception as e:
    st.error("Supabase Counter Error:")
    st.code(str(e))
