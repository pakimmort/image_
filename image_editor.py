import streamlit as st
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import cv2
from rembg import remove
from io import BytesIO

# --- Configuration ---
st.set_page_config(page_title="Pro Image Editor", page_icon="🎨", layout="wide")
st.title("🎨 Advanced Image Editor (Smart Filters + Blurs + Background Changer)")

# ------------------- Helper Functions -------------------

def remove_bg(img):
    """Uses rembg to remove the background and returns a PNG with transparency."""
    img_bytes = BytesIO()
    img.save(img_bytes, format="PNG")
    img_bytes.seek(0)
    
    result_bytes = remove(img_bytes.read())
    
    result = Image.open(BytesIO(result_bytes))
    return result

def pil_to_cv(img):
    """Converts a PIL image (RGB or RGBA) to an OpenCV BGR image."""
    if img.mode == 'RGBA':
        cv_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)
    else:
        cv_img = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    return cv_img

def cv_to_pil(img):
    """Converts an OpenCV BGR or BGRA image back to a PIL RGB or RGBA image."""
    if img.ndim == 3 and img.shape[2] == 4: # BGRA
        return Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGRA2RGBA))
    else: # BGR
        return Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

def apply_motion_blur(img, size=15):
    kernel = np.zeros((size, size))
    kernel[int((size - 1)/2), :] = np.ones(size)
    kernel = kernel / size
    return cv2.filter2D(img, -1, kernel)

def apply_cartoon(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.medianBlur(gray, 5)
    edges = cv2.adaptiveThreshold(edges, 255,
                                    cv2.ADAPTIVE_THRESH_MEAN_C,
                                    cv2.THRESH_BINARY, 9, 9)
    color = cv2.bilateralFilter(img, 9, 300, 300)
    cartoon = cv2.bitwise_and(color, color, mask=edges)
    return cartoon

def apply_warm(img):
    increase = np.uint8([20, 10, 0])
    return cv2.add(img, increase)

def apply_cold(img):
    decrease = np.uint8([0, 10, 20])
    return cv2.subtract(img, decrease)

def auto_enhance(img_pil):
    img_pil = ImageEnhance.Color(img_pil).enhance(1.3)
    img_pil = ImageEnhance.Contrast(img_pil).enhance(1.2)
    img_pil = ImageEnhance.Sharpness(img_pil).enhance(1.1)
    return img_pil

def combine_images(foreground_img, background_img):
    """
    Overlays a foreground image (with transparency/alpha channel) 
    onto a new background image. Both images are resized to match the foreground.
    """
    # 1. Foreground Image (must be RGBA)
    if foreground_img.mode != 'RGBA':
        foreground_img = foreground_img.convert('RGBA')
    
    fg_w, fg_h = foreground_img.size

    # 2. Background Image (Resize to match Foreground)
    background_img = background_img.resize((fg_w, fg_h)).convert('RGB')
    
    # 3. Use PIL's built-in paste mechanism for alpha blending
    # Create a copy of the background resized to RGBA for blending
    final_img = background_img.convert('RGBA')
    
    # Paste the foreground (which has the alpha channel) onto the background
    # The last argument (foreground_img) acts as the mask
    final_img.paste(foreground_img, (0, 0), foreground_img) 
    
    # Return the final blended image as RGB
    return final_img.convert('RGB')

# ------------------- File Upload (Main Image) -------------------

uploaded = st.file_uploader("Upload the Main Image", type=["jpg", "png", "jpeg"], key="main_upload")

if uploaded:
    img = Image.open(uploaded)
    # Ensure initial image is RGB for consistent processing before BG removal
    if img.mode != 'RGB':
        img = img.convert('RGB')
        
    original = img.copy()
    st.image(img, caption="Original Image", use_container_width=True)

    st.sidebar.header("🛠 Tools & Controls")

    # ------------------- Background Changer Panel -------------------
    st.sidebar.header("🖼 Background Changer")
    
    # Upload New Background
    bg_uploaded = st.sidebar.file_uploader("Upload New Background Image", type=["jpg", "png", "jpeg"], key="bg_upload")
    
    if st.sidebar.button("APPLY NEW BACKGROUND", key="apply_bg_btn"):
        if bg_uploaded:
            with st.spinner("Removing background and applying new one..."):
                # 1. Remove background from the main image
                foreground_with_alpha = remove_bg(img.convert('RGBA'))
                
                # 2. Open and prepare the new background image
                new_bg_img = Image.open(bg_uploaded)
                
                # 3. Combine foreground and new background
                img = combine_images(foreground_with_alpha, new_bg_img)
                
                # Update the main image for further processing
                original = img.copy() 
                
        else:
            st.sidebar.warning("Please upload a new background image first.")
            
    # If the user only wants to remove the background without adding a new one
    st.sidebar.subheader("Background Removal (Transparent)")
    if st.sidebar.button("Remove Background (Transparent)", key="remove_bg_btn"):
        with st.spinner("Removing background..."):
            # Ensure output is RGBA
            img = remove_bg(img.convert('RGBA'))


    # --- Rest of the Existing Controls ---

    # Resize
    st.sidebar.subheader("Resize")
    new_w = st.sidebar.number_input("Width", value=img.width, key="width_input")
    new_h = st.sidebar.number_input("Height", value=img.height, key="height_input")
    if st.sidebar.button("Apply Resize", key="resize_btn"):
        img = img.resize((int(new_w), int(new_h)))

    # Rotate / Flip
    st.sidebar.subheader("Rotate & Flip")
    rotate_deg = st.sidebar.slider("Rotate Degrees", 0, 360, 0)
    img = img.rotate(rotate_deg, expand=True) # expand=True added for clean rotation

    if st.sidebar.button("Flip Horizontal", key="flip_h"):
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    if st.sidebar.button("Flip Vertical", key="flip_v"):
        img = img.transpose(Image.FLIP_TOP_BOTTOM)

    # Grayscale
    st.sidebar.subheader("Grayscale")
    gray_Scale = st.sidebar.checkbox("Convert to grayscale")
    if gray_Scale:
        img = img.convert("L").convert("RGB") # Convert to 'L' then back to 'RGB'

    # ------------------- Blur Panel -------------------
    st.sidebar.subheader("Blur Options")
    blur_type = st.sidebar.selectbox(
        "Choose Blur",
        ["None", "Gaussian Blur", "Box Blur", "Median Blur", "Motion Blur"]
    )
    blur_strength = st.sidebar.slider("Blur Strength", 1, 25, 5)
    
    # Convert to CV for blurs (ensure RGB first if it's RGBA after BG removal)
    # CV functions only work reliably on 3-channel (RGB/BGR) images for these filters
    if blur_type != "None":
        if img.mode == 'RGBA':
            cv_img = pil_to_cv(img.convert('RGB'))
        else:
            cv_img = pil_to_cv(img)

        if blur_type == "Gaussian Blur":
            cv_img = cv2.GaussianBlur(cv_img, (blur_strength*2+1, blur_strength*2+1), 0)
        elif blur_type == "Box Blur":
            cv_img = cv2.blur(cv_img, (blur_strength, blur_strength))
        elif blur_type == "Median Blur":
            cv_img = cv2.medianBlur(cv_img, blur_strength if blur_strength % 2 == 1 else blur_strength + 1)
        elif blur_type == "Motion Blur":
            cv_img = apply_motion_blur(cv_img, blur_strength)

        img = cv_to_pil(cv_img)


    # ------------------- Smart Filters Panel -------------------
    st.sidebar.header("✨ Smart AI Filters")
    filter_choice = st.sidebar.selectbox(
        "Choose Filter",
        ["None", "Auto Enhance", "Cartoonify", "Warm Cinematic", "Cold Cyber"]
    )
    
    if filter_choice != "None":
        # Ensure image is RGB before applying CV filters (or Auto Enhance)
        img = img.convert('RGB')
        
        if filter_choice == "Auto Enhance":
            img = auto_enhance(img)
        else:
            cv_img_filter = pil_to_cv(img)
            if filter_choice == "Cartoonify":
                cv_img_filter = apply_cartoon(cv_img_filter)
            elif filter_choice == "Warm Cinematic":
                cv_img_filter = apply_warm(cv_img_filter)
            elif filter_choice == "Cold Cyber":
                cv_img_filter = apply_cold(cv_img_filter)
            
            img = cv_to_pil(cv_img_filter)


    # ------------------- Display Output -------------------
    st.header("📤 Edited Image Preview")
    # Display the final image, handling potential RGBA if only BG removal was done
    st.image(img, use_container_width=True)

    # ------------------- Download Button -------------------
    buffer = BytesIO()
    # Save as PNG to preserve transparency if applicable
    img.save(buffer, format="PNG") 
    st.download_button(
        label="Download Final Image", 
        data=buffer.getvalue(), 
        file_name = "edited_image.png", 
        mime="image/png"
    )

else:
    st.info("Upload an image to start editing.")
