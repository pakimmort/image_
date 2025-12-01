import streamlit as st
from PIL import Image
from io import BytesIO
from rembg import remove

def resize_image(img, w, h):
    return img.resize((w, h))
def image_grayscale(img):
    return img.convert("L")
def remove_bacckground(img):
    result = remove(img)
    return result

st.set_page_config(page_title="Image Editor🖼", page_icon="🎨", layout="centered")
st.title("🎨Image Editor")

upload_file = st.file_uploader("Upload an image", type=["png", "jpg", "jpeg"])

if upload_file is not None:
    image = Image.open(upload_file)
    tabs = st.tabs(["📏Resize Image", "🎩Gray scale Image", "✨Remove Background", "💾Download Image"])

    with tabs[0]:
        st.subheader("Resize Image")
        width = st.slider("Enter width", min_value = 1, max_value=3000, value=image.size[0], step=1)
        height = st.slider("Enter height", min_value=1, max_value=3000, value=image.size[0], step=1)
        if st.button("Resize Image"):
            image = resize_image(image, width, height)
            st.image(image)
    with tabs[1]:
        st.subheader("Grayscale Image")
        if st.button("Grayscale Image"):
            image = image_grayscale(image)
            st.image(image)
    
    with tabs[2]:
        st.subheader("Remove Background")
        if st.button("Remove Background"):
            image = remove_bacckground(image)
            st.image(image)

    with tabs[3]:
        st.subheader("Download Image")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        st.download_button(label="Download Final Image", data=buffer.getvalue(), file_name = "edited_image.png", mime="image/png")
        st.image(image)