// Start the webcam
const video = document.getElementById('video');
navigator.mediaDevices.getUserMedia({ video: true })
  .then((stream) => {
    video.srcObject = stream;
  })
  .catch((err) => {
    alert("Error accessing camera: " + err);
  });

function captureAndSend() {
  const canvas = document.getElementById('canvas');
  const regNo = document.getElementById('regNo').value.trim();

  if (!regNo) {
    alert("Please enter a registration number.");
    return;
  }

  // Draw the current frame from the video onto the canvas
  const context = canvas.getContext('2d');
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  context.drawImage(video, 0, 0, canvas.width, canvas.height);

  // Convert image to base64
  const imageData = canvas.toDataURL('image/jpeg');

  // Send data to backend
  fetch('/register', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      reg_number: regNo,
      image: imageData
    })
  })
  .then(res => res.json())
  .then(data => {
    alert(data.message);
  })
  .catch(err => {
    alert("Something went wrong: " + err);
  });
}
