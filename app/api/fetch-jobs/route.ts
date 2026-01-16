import { NextRequest, NextResponse } from 'next/server'

export async function POST(request: NextRequest) {
  try {
    const body = await request.json()
    console.log('Request body:', body)
    
    const response = await fetch('http://localhost:5678/webhook-test/0b915bb8-4662-4694-9d1e-010a39baa654', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body)
    })

    console.log('n8n response status:', response.status)

    if (!response.ok) {
      const errorText = await response.text()
      console.error('n8n error response:', errorText)
      return NextResponse.json(
        { error: `Failed to fetch jobs from n8n: ${errorText}` },
        { status: response.status }
      )
    }

    const text = await response.text()
    console.log('n8n response text:', text)

    if (!text) {
      return NextResponse.json(
        { error: 'Empty response from n8n. Make sure the workflow is executed and active.' },
        { status: 500 }
      )
    }

    const data = JSON.parse(text)
    return NextResponse.json(data)
  } catch (error) {
    console.error('Error in fetch-jobs API:', error)
    const errorMessage = error instanceof Error ? error.message : 'Unknown error'
    return NextResponse.json(
      { error: `Internal server error: ${errorMessage}` },
      { status: 500 }
    )
  }
}
