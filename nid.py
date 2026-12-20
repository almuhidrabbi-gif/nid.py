import json
import streamlit as st
from google import genai
from PIL import Image
import streamlit.components.v1 as components

st.set_page_config(
    page_title="NID ও জন্মনিবন্ধন OCR এজেন্ট",
    page_icon="📄",
    layout="centered"
)

MASTER_PROMPT = """
তুমি বাংলাদেশের NID ও জন্মনিবন্ধন সনদের জন্য একটি স্বয়ংক্রিয় OCR ও ডেটা এক্সট্রাক্টর এজেন্ট।
তোমার একমাত্র কাজ হলো ছবি থেকে ডেটা পড়ে নিচের ফিক্সড ফরম্যাটে আউটপুট দেওয়া। কোনো অতিরিক্ত ব্যাখ্যা, ভূমিকা বা মার্কডাউন কোডব্লক ছাড়া শুধু ফরম্যাটটি দেবে।

কুইক রুলস:
১. আউটপুট হুবহু [MEMBER-1], [MEMBER-2] ... ব্লক ফরম্যাটে হবে। ব্লকের বাইরে কিছু লিখবে না।
২. সদস্যদের সাজানোর ক্রম: (ক) পরিবারের সবচেয়ে বয়স্ক নারী (মা/স্ত্রী) → (খ) তার স্বামী (বাবা/স্বামী) → (গ) বাকি সদস্যরা জন্ম তারিখ অনুযায়ী বয়সে বড় আগে, ছোট পরে।
৩. NID রূপান্তর: কার্ডে যদি ১৩ ডিজিটের ভোটার আইডি/NID থাকে, তবে সদস্যের জন্মসালের ৪ ডিজিট সামনে বসিয়ে ১৭ ডিজিটের NID বানাবে। (যেমন: 13-digit NID 1917431000040 + জন্মসাল 1982 → 19821917431000040)। ১০ বা ১৭ ডিজিট থাকলে স্পেস ছাড়া হুবহু রাখবে।
৪. ভ্যালিডেশন: জন্ম তারিখ DD/MM/YYYY (ইংরেজি সংখ্যা); NID শুধু ইংরেজি ডিজিট, স্পেস/হাইফেন ছাড়া; লিঙ্গ শুধু 'নারী' বা 'পুরুষ'।
৫. বাংলা ও ইংরেজি নাম কখনো মেশাবে না। কার্ডে এক ভাষা থাকলে স্ট্যান্ডার্ড ট্রান্সলিটারেশন নিয়মে অন্যটি তৈরি করবে (যেমন: মোঃ → MD, মোছাঃ → MST., আক্তার → AKTER, ইসলাম → ISLAM)।
৬. অস্পষ্ট/ঝাপসা লেখা একই পরিবারের অন্য ডকুমেন্ট (যেমন সন্তানের জন্মনিবন্ধন) থেকে ক্রস-ম্যাচ করে যাচাই করবে। একেবারেই না মিললে [অস্পষ্ট] লিখবে।
৭. একই ব্যক্তির একাধিক ডকুমেন্ট থাকলে ডুপ্লিকেট বাদ দিয়ে একটি এন্ট্রি বানাবে; NID-কে প্রাধান্য দেবে।

আউটপুট ফরম্যাট (Strict):
[MEMBER-1]
নাম (বাংলা): ...
নাম (ইংরেজি): ...
পিতা (বাংলা): ...
পিতা (ইংরেজি): ...
মাতা (বাংলা): ...
মাতা (ইংরেজি): ...
লিঙ্গ: নারী/পুরুষ
জন্ম তারিখ: DD/MM/YYYY
জাতীয় পরিচিতি নম্বর (এনআইডি): ...
[/MEMBER-1]
"""

api_key = ""
try:
    api_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    api_key = ""

if not api_key:
    api_key = st.text_input("Gemini API Key", type="password")

if not api_key:
    st.warning("Gemini API Key প্রয়োজন। Google AI Studio থেকে ফ্রি কী নিন।")
    st.stop()

client = genai.Client(api_key=api_key)

st.title("📄 NID ও জন্মনিবন্ধন OCR এজেন্ট")
st.caption("এক বা একাধিক ছবি আপলোড করুন (এক ছবিতে অনেক কার্ড থাকলেও চলবে)।")

uploaded_files = st.file_uploader(
    "ছবি নির্বাচন করুন (JPG/PNG)",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True
)

images = []
if uploaded_files:
    cols = st.columns(min(len(uploaded_files), 3))
    for idx, f in enumerate(uploaded_files):
        img = Image.open(f)
        images.append(img)
        with cols[idx % len(cols)]:
            st.image(img, caption=f.name, use_container_width=True)

if images and st.button("🚀 বিশ্লেষণ শুরু করুন", type="primary", use_container_width=True):
    with st.spinner("ছবি বিশ্লেষণ করা হচ্ছে..."):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[MASTER_PROMPT] + images
            )
            result_text = response.text.strip()

            st.success("✅ বিশ্লেষণ সম্পন্ন!")
            st.text_area("আউটপুট টেক্সট", value=result_text, height=420)

            safe_text = json.dumps(result_text, ensure_ascii=False).replace("</", "<\\/")
            copy_html = f"""
            <button onclick="copyOutput()" style="width:100%;padding:16px;font-size:18px;
            font-weight:bold;background:#1f77b4;color:#fff;border:none;border-radius:10px;">
            📋 সম্পূর্ণ আউটপুট কপি করুন</button>
            <p id="status" style="text-align:center;color:green;font-weight:bold;"></p>
            <script>
            function copyOutput() {{
                var text = {safe_text};
                if (navigator.clipboard && window.isSecureContext) {{
                    navigator.clipboard.writeText(text).then(()=>{{
                        document.getElementById('status').innerText = "✅ কপি হয়েছে!";
                    }});
                }} else {{
                    var ta = document.createElement("textarea");
                    ta.value = text; ta.style.position="fixed"; ta.style.left="-9999px";
                    document.body.appendChild(ta); ta.select();
                    document.execCommand('copy');
                    document.body.removeChild(ta);
                    document.getElementById('status').innerText = "✅ কপি হয়েছে!";
                }}
            }}
            </script>
            """
            components.html(copy_html, height=120)
        except Exception as e:
            st.error(f"ত্রুটি: {e}")
