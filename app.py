
import streamlit as st
import pytesseract
import base64

from PIL import Image
from docx import Document
from io import BytesIO
from openai import OpenAI


# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="JPG to Word Converter | AI VTU Solver",
    page_icon="📄",
    layout="centered"
)

st.title("📄 JPG to Word Converter")
st.write("Convert images into editable Word documents.")


# ---------------- TWO SECTIONS ----------------

tab1, tab2 = st.tabs([
    "🖼️ JPG to Word Converter",
    "🤖 AI VTU Question Paper Solver"
])


# =================================================
# SECTION 1: EXISTING JPG TO WORD CONVERTER
# =================================================

with tab1:

    st.header("JPG to Word Converter")

    st.write("Convert JPG and PNG images into editable Word documents.")

    uploaded_file = st.file_uploader(
        "Upload your JPG image",
        type=["jpg", "jpeg", "png"],
        key="converter_upload"
    )

    if uploaded_file is not None:

        image = Image.open(uploaded_file)

        st.image(
            image,
            caption="Uploaded Image",
            use_container_width=True
        )

        if st.button("Convert to Word", key="convert_button"):

            with st.spinner("Extracting text..."):

                extracted_text = pytesseract.image_to_string(image)

                doc = Document()
                doc.add_heading("Converted Content", level=1)
                doc.add_paragraph(extracted_text)

                output = BytesIO()
                doc.save(output)
                output.seek(0)

            st.success("Conversion completed!")

            st.download_button(
                label="Download Word Document",
                data=output,
                file_name="converted_document.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )


# =================================================
# SECTION 2: AI VTU QUESTION PAPER SOLVER
# =================================================

with tab2:

    st.header("🤖 AI VTU Question Paper Solver")

    st.write(
        "Upload your VTU question paper and get answers "
        "for all questions."
    )

    st.info(
        "Upload a PDF, JPG or PNG question paper. "
        "AI will read the questions and prepare answers."
    )

    question_file = st.file_uploader(
        "Upload VTU Question Paper",
        type=["pdf", "jpg", "jpeg", "png"],
        key="solver_upload"
    )

    answer_style = st.selectbox(
        "Select answer format",
        [
            "Simple exam-writing language",
            "2 Marks Answers",
            "5 Marks Answers",
            "10 Marks Answers",
            "Detailed Answers"
        ]
    )

    extra_instructions = st.text_area(
        "Additional instructions (optional)",
        placeholder="Example: Include diagrams, formulas and examples."
    )

    def create_answer_document(answer_text):

        doc = Document()

        doc.add_heading(
            "VTU Question Paper - AI Generated Answers",
            level=1
        )

        for line in answer_text.splitlines():

            line = line.strip()

            if not line:
                continue

            if line.startswith("### "):
                doc.add_heading(line[4:], level=3)

            elif line.startswith("## "):
                doc.add_heading(line[3:], level=2)

            elif line.startswith("# "):
                doc.add_heading(line[2:], level=1)

            elif line.startswith("- ") or line.startswith("* "):
                doc.add_paragraph(
                    line[2:],
                    style="List Bullet"
                )

            else:
                doc.add_paragraph(line)

        output = BytesIO()
        doc.save(output)
        output.seek(0)

        return output


    if st.button("🚀 Generate Answers", type="primary"):

        if question_file is None:

            st.warning("Please upload a question paper first.")

        elif question_file.size > 20 * 1024 * 1024:

            st.error("Please upload a file smaller than 20 MB.")

        else:

            api_key = st.secrets.get("OPENAI_API_KEY", "")

            model_name = st.secrets.get(
                "OPENAI_MODEL",
                "gpt-6.3-astra"
            )

            if not api_key:

                st.error(
                    "OpenAI API key is missing. "
                    "Please add OPENAI_API_KEY in Streamlit Secrets."
                )

            else:

                try:

                    client = OpenAI(api_key=api_key)

                    instructions = f"""
You are an experienced VTU engineering examination tutor.

Read the uploaded question paper carefully.

YOUR TASK:

1. Identify every question and sub-question.
2. Generate answers for ALL questions.
3. Do not skip any question.
4. Preserve the original question numbering.
5. Include both alternatives in OR questions.
6. Use simple, clear exam-writing language.
7. Organize answers using headings and bullet points.
8. Include relevant formulas and examples.
9. Include simple labelled diagrams where appropriate.
10. Match the answer length to the selected format.
11. Do not invent information if a question is unclear.
12. Clearly mention if any question cannot be read.

ANSWER FORMAT:
{answer_style}

ADDITIONAL INSTRUCTIONS:
{extra_instructions}

Prepare the answers in the same order as the question paper.
"""

                    file_bytes = question_file.getvalue()
                    filename = question_file.name.lower()

                    with st.spinner(
                        "AI is reading the question paper and preparing answers..."
                    ):

                        if filename.endswith(".pdf"):

                            uploaded_api_file = client.files.create(
                                file=(
                                    question_file.name,
                                    file_bytes,
                                    "application/pdf"
                                ),
                                purpose="user_data"
                            )

                            response = client.responses.create(
                                model=model_name,
                                input=[
                                    {
                                        "role": "user",
                                        "content": [
                                            {
                                                "type": "input_file",
                                                "file_id": uploaded_api_file.id,
                                                "detail": "high"
                                            },
                                            {
                                                "type": "input_text",
                                                "text": instructions
                                            }
                                        ]
                                    }
                                ],
                                max_output_tokens=12000
                            )

                        else:

                            image_base64 = base64.b64encode(
                                file_bytes
                            ).decode("utf-8")

                            if filename.endswith(".png"):
                                mime_type = "image/png"
                            else:
                                mime_type = "image/jpeg"

                            image_url = (
                                f"data:{mime_type};base64,{image_base64}"
                            )

                            response = client.responses.create(
                                model=model_name,
                                input=[
                                    {
                                        "role": "user",
                                        "content": [
                                            {
                                                "type": "input_image",
                                                "image_url": image_url,
                                                "detail": "high"
                                            },
                                            {
                                                "type": "input_text",
                                                "text": instructions
                                            }
                                        ]
                                    }
                                ],
                                max_output_tokens=12000
                            )

                    answers = response.output_text

                    if answers:

                        st.session_state["vtu_answers"] = answers

                        st.success("Answers generated successfully!")

                        if getattr(response, "status", None) == "incomplete":
                            st.warning(
                                "The answer may be incomplete because "
                                "the output limit was reached."
                            )

                    else:

                        st.error("No answers were returned. Please try again.")

                except Exception as e:

                    st.error("Unable to generate answers.")
                    st.error(str(e))


    # DISPLAY ANSWERS AND WORD DOWNLOAD

    if "vtu_answers" in st.session_state:

        st.divider()

        st.subheader("📚 Generated Answers")

        st.markdown(st.session_state["vtu_answers"])

        word_output = create_answer_document(
            st.session_state["vtu_answers"]
        )

        st.download_button(
            label="📥 Download All Answers as Word",
            data=word_output,
            file_name="VTU_Question_Paper_Answers.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )

        if st.button("Clear Generated Answers"):

            del st.session_state["vtu_answers"]
            st.rerun()


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "AI-generated answers are intended for educational purposes. "
    "Please verify answers with your textbooks and VTU syllabus."
)
