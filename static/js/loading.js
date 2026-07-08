const messages = [
    "Analyzing your profile...",
    "Identifying your skill gaps...",
    "Consulting IBM Granite AI...",
    "Creating personalized roadmap...",
    "Preparing project recommendations...",
    "Generating interview questions...",
    "Almost done...",
    "Wrapping up your learning plan...",
    "Just a moment more..."
];

let i = 0;
const status = document.getElementById("statusText");

// Cycle through messages, then loop the last two to handle long waits
setInterval(() => {
    i++;
    if (i < messages.length) {
        status.innerText = messages[i];
    } else {
        // Loop between last two messages so box never goes blank
        status.innerText = messages[i % 2 === 0 ? messages.length - 1 : messages.length - 2];
    }
}, 2000);
