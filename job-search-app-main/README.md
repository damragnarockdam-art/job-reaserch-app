# Job Search App

## Overview

This is a modern job search application built with Next.js, designed to help users find and apply to jobs efficiently. The app integrates with LinkedIn for job scraping using an n8n backend workflow, and includes features for fetching job listings and sending messages.

![Job Search App Screenshot](job-search-app-main/image.png)
# Job Search App

## Overview

This is a modern job search application built with Next.js, designed to help users find and apply to jobs efficiently. The app integrates with LinkedIn for job scraping using an n8n backend workflow, and includes features for fetching job listings and sending messages.

![Job Search App Screenshot](./image.png)

## Features

- **Job Fetching**: Retrieve job listings from LinkedIn via API integration.
- **Messaging**: Send messages related to job applications.
- **Responsive Design**: Built with modern UI components for a seamless user experience.
- **Backend Automation**: Uses n8n for automated job scraping and data processing.

## Tech Stack

- **Frontend**: Next.js, React, TypeScript
- **Styling**: Tailwind CSS (via components)
- **Backend**: Next.js API Routes
- **Automation**: n8n (workflow in `linkedin job scrapper api (1).json`)

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/damragnarockdam-art/job-search-app.git
   cd job-search-app
   ```

2. Install dependencies:
   ```bash
   npm install
   # or
   pnpm install
   ```

3. Set up the n8n workflow:
   - Import the `linkedin job scrapper api (1).json` file into your n8n instance.
   - Configure the necessary credentials and endpoints for LinkedIn scraping.

4. Run the development server:
   ```bash
   npm run dev
   # or
   pnpm dev
   ```

5. Open http://localhost:3000 in your browser.

## n8n Workflow

The `linkedin job scrapper api (1).json` file contains the n8n workflow for scraping job data from LinkedIn. To use it:

- Install n8n (self-hosted or cloud).
- Import the JSON file.
- Set up LinkedIn API credentials if required.
- Run the workflow to fetch job data.
