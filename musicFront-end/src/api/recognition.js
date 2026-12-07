const END_SERVICE_URL = 'http://localhost:5002'

export async function analyzeScore(file) {
  const formData = new FormData()
  formData.append('file', file)  // 改成 'file'

  const response = await fetch(END_SERVICE_URL + '/upload', {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
  return response.json()
}