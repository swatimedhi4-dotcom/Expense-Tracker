// Replace this with your YouTube video ID, for example: "dQw4w9WgXcQ"
const SPENDLY_YOUTUBE_VIDEO_ID = "";

const videoTrigger = document.getElementById("video-trigger");
const videoModal = document.getElementById("video-modal");
const videoModalClose = document.getElementById("video-modal-close");
const videoFrame = document.getElementById("video-frame");

function openVideoModal() {
    if (!videoModal) return;

    videoModal.hidden = false;
    document.body.classList.add("modal-open");

    if (SPENDLY_YOUTUBE_VIDEO_ID) {
        videoFrame.innerHTML =
            '<iframe src="https://www.youtube.com/embed/' +
            encodeURIComponent(SPENDLY_YOUTUBE_VIDEO_ID) +
            '?autoplay=1&rel=0&playsinline=1" title="Spendly product video" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>';
    } else {
        videoFrame.innerHTML =
            '<div class="video-config-message"><strong>Video coming soon</strong><p>Add your YouTube video ID in <code>main.js</code> to show the demo here.</p></div>';
    }

    videoModalClose.focus();
}

function closeVideoModal() {
    if (!videoModal) return;

    videoModal.hidden = true;
    document.body.classList.remove("modal-open");
    videoFrame.innerHTML = "";
    if (videoTrigger) videoTrigger.focus();
}

if (videoTrigger) videoTrigger.addEventListener("click", openVideoModal);
if (videoModalClose) videoModalClose.addEventListener("click", closeVideoModal);

if (videoModal) {
    videoModal.addEventListener("click", (event) => {
        if (event.target.classList.contains("video-modal-backdrop")) {
            closeVideoModal();
        }
    });
}

document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && videoModal && !videoModal.hidden) {
        closeVideoModal();
    }
});

document.querySelectorAll(".expense-delete-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
        const confirmed = window.confirm(
            "Delete this expense? This action cannot be undone."
        );
        if (!confirmed) {
            event.preventDefault();
        }
    });
});
