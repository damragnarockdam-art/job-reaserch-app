"use client"

import { useState, useEffect } from "react"
import { Search, MessageCircle, Mail, Sparkles, Rocket, Zap, Moon, Sun, ChevronLeft, ChevronRight, X, ExternalLink } from "lucide-react"
import { motion, AnimatePresence } from "framer-motion"

const JOBS_PER_PAGE = 6

interface Job {
  id: number
  company: string
  title: string
  description: string
  logo: string
  location?: string
  companyWebsite?: string
  companyDescription?: string
  // Store original data for sending back
  originalData?: {
    title: string
    companyName: string
    companyLogo: string
    location: string
    descriptionText: string
    companyWebsite: string
    companyDescription: string
  }
}

export default function FutureJobsAI() {
  const [searchQuery, setSearchQuery] = useState("")
  const [jobs, setJobs] = useState<Job[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [theme, setTheme] = useState<"dark" | "light">("dark")
  const [hoveredCard, setHoveredCard] = useState<number | null>(null)
  const [currentPage, setCurrentPage] = useState(1)
  const [expandedJob, setExpandedJob] = useState<Job | null>(null)

  const toggleTheme = () => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"))
  }

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark")
  }, [theme])

  const handleSearch = async () => {  
    if (!searchQuery.trim()) {
      alert("Please enter a LinkedIn job search URL")
      return
    }

    setIsLoading(true)
    setCurrentPage(1)
    
    try {
      const response = await fetch("/api/fetch-jobs", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          link: searchQuery
        })
      })

      // Check if response has content
      const text = await response.text()
      
      if (!response.ok) {
        let errorMessage = `HTTP error! status: ${response.status}`
        try {
          const errorData = JSON.parse(text)
          errorMessage = errorData.error || errorMessage
        } catch (e) {
          // If can't parse, use the text as is
          errorMessage = text || errorMessage
        }
        throw new Error(errorMessage)
      }

      if (!text) {
        throw new Error("Empty response from server")
      }

      let data
      try {
        data = JSON.parse(text)
      } catch (parseError) {
        console.error("Failed to parse JSON:", text)
        throw new Error("Invalid JSON response from server")
      }
      
      // Check if data is an array
      if (!Array.isArray(data)) {
        throw new Error("Invalid response format: expected an array of jobs")
      }

      // Check if data is empty
      if (data.length === 0) {
        alert("No jobs found for this search. Try a different LinkedIn URL.")
        setJobs([])
        return
      }
      
      // Transform the API data to match our Job interface
      const transformedJobs: Job[] = data.map((item: any, index: number) => ({
        id: index + 1,
        company: item.companyName || "Unknown Company",
        title: item.title || "No Title",
        description: item.descriptionText || item.companyDescription || "No description available",
        logo: item.companyLogo || "/placeholder-logo.jpg",
        location: item.location,
        companyWebsite: item.companyWebsite,
        companyDescription: item.companyDescription,
        // Store original data for sending back
        originalData: {
          title: item.title || "",
          companyName: item.companyName || "",
          companyLogo: item.companyLogo || "",
          location: item.location || "",
          descriptionText: item.descriptionText || "",
          companyWebsite: item.companyWebsite || "",
          companyDescription: item.companyDescription || ""
        }
      }))
      
      setJobs(transformedJobs)
    } catch (error) {
      console.error("Error fetching jobs:", error)
      const errorMessage = error instanceof Error ? error.message : "Unknown error occurred"
      alert(`Failed to fetch jobs: ${errorMessage}\n\nPlease make sure:\n- The LinkedIn URL is correct\n- The n8n workflow is active and executed\n- The webhook endpoint is accessible`)
      setJobs([])
    } finally {
      setIsLoading(false)
    }
  }

  const handleSendMessage = async (jobId: number) => {
    const job = jobs.find((job) => job.id === jobId)
    if (!job || !job.originalData) {
      alert("Job data not found")
      return
    }

    try {
      const response = await fetch("/api/send-message", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(job.originalData)
      })

      if (response.ok) {
        alert(`Message sent successfully for: ${job.title}`)
      } else {
        alert(`Failed to send message. Status: ${response.status}`)
      }
    } catch (error) {
      console.error("Error sending message:", error)
      alert("Failed to send message. Please make sure the n8n endpoint is running.")
    }
  }

  const handleViewMessages = (jobId: number) => {
    alert(`Viewing messages for job: ${jobs.find((job) => job.id === jobId)?.title}`)
  }

  const totalPages = Math.ceil(jobs.length / JOBS_PER_PAGE)
  const paginatedJobs = jobs.slice((currentPage - 1) * JOBS_PER_PAGE, currentPage * JOBS_PER_PAGE)

  return (
    <div
      className={`min-h-screen transition-colors duration-300 ${
        theme === "dark"
          ? "bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900"
          : "bg-gradient-to-br from-blue-50 via-purple-50 to-pink-50"
      }`}
    >
      {/* Animated Background Elements */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <motion.div
          className={`absolute -top-40 -right-40 w-80 h-80 ${
            theme === "dark" ? "bg-purple-500" : "bg-purple-300"
          } rounded-full mix-blend-multiply filter blur-xl opacity-20`}
          animate={{
            scale: [1, 1.2, 1],
            rotate: [0, 180, 360],
          }}
          transition={{
            duration: 20,
            repeat: Number.POSITIVE_INFINITY,
            ease: "linear",
          }}
        />
        <motion.div
          className={`absolute -bottom-40 -left-40 w-80 h-80 ${
            theme === "dark" ? "bg-cyan-500" : "bg-cyan-300"
          } rounded-full mix-blend-multiply filter blur-xl opacity-20`}
          animate={{
            scale: [1.2, 1, 1.2],
            rotate: [360, 180, 0],
          }}
          transition={{
            duration: 25,
            repeat: Number.POSITIVE_INFINITY,
            ease: "linear",
            delay: 5,
          }}
        />
        <motion.div
          className={`absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-80 h-80 ${
            theme === "dark" ? "bg-pink-500" : "bg-pink-300"
          } rounded-full mix-blend-multiply filter blur-xl opacity-20`}
          animate={{
            scale: [1, 1.3, 1],
            y: [-20, 20, -20],
          }}
          transition={{
            duration: 15,
            repeat: Number.POSITIVE_INFINITY,
            ease: "easeInOut",
          }}
        />
      </div>

      {/* Header */}
      <motion.header
        initial={{ y: -100, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.8, ease: "easeOut" }}
        className={`relative z-10 ${
          theme === "dark"
            ? "bg-black/20 backdrop-blur-lg border-b border-white/10"
            : "bg-white/70 backdrop-blur-lg border-b border-gray-200"
        }`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <motion.div className="flex items-center gap-3" whileHover={{ scale: 1.05 }}>
              <motion.div
                className="w-10 h-10 bg-gradient-to-r from-purple-500 to-pink-500 rounded-lg flex items-center justify-center"
                animate={{
                  rotate: [0, 360],
                }}
                transition={{
                  duration: 8,
                  repeat: Number.POSITIVE_INFINITY,
                  ease: "linear",
                }}
              >
                <Rocket className="w-6 h-6 text-white" />
              </motion.div>
              <h1
                className={`text-3xl font-bold ${
                  theme === "dark"
                    ? "bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent"
                    : "bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent"
                }`}
              >
                FutureJobs AI
              </h1>
            </motion.div>
            <div className="flex items-center gap-4">
              <div
                className={`hidden sm:flex items-center gap-2 text-sm ${
                  theme === "dark" ? "text-gray-300" : "text-gray-600"
                }`}
              >
                <Zap className="w-4 h-4 text-yellow-400" />
                Connecting talent with tomorrow
              </div>
              <motion.button
                whileHover={{ scale: 1.1 }}
                whileTap={{ scale: 0.95 }}
                onClick={toggleTheme}
                className={`p-2 rounded-lg transition-all duration-300 ${
                  theme === "dark"
                    ? "bg-purple-600 hover:bg-purple-700 text-white"
                    : "bg-gray-200 hover:bg-gray-300 text-gray-700"
                }`}
              >
                {theme === "dark" ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
              </motion.button>
            </div>
          </div>
        </div>
      </motion.header>

      {/* Search Section - Centered */}
      <motion.div
        initial={{ opacity: 0, y: 50 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.2, ease: "easeOut" }}
        className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-12"
      >
        <div className="text-center mb-12">
          <motion.h2
            className={`text-5xl font-bold ${theme === "dark" ? "text-white" : "text-gray-900"} mb-4`}
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.4, ease: "easeOut" }}
          >
            Find Your
            <span
              className={`bg-gradient-to-r from-cyan-400 via-purple-400 to-pink-400 ${
                theme === "dark" ? "bg-clip-text text-transparent" : "text-transparent bg-clip-text"
              } ml-2`}
            >
              Future
            </span>
          </motion.h2>
          <motion.p
            className={`text-xl ${theme === "dark" ? "text-gray-300" : "text-gray-600"} max-w-2xl mx-auto`}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.6, ease: "easeOut" }}
          >
            Discover cutting-edge opportunities in AI, quantum computing, biotech, and space exploration
          </motion.p>
        </div>

        {/* Centered Search Bar */}
        <div className="max-w-4xl mx-auto">
          <motion.div
            className={`${
              theme === "dark"
                ? "bg-black/40 backdrop-blur-lg border border-white/10"
                : "bg-white/70 backdrop-blur-lg border border-gray-200"
            } rounded-2xl p-8 shadow-2xl`}
            whileHover={{
              scale: 1.02,
              boxShadow:
                theme === "dark"
                  ? "0 25px 50px -12px rgba(139, 92, 246, 0.25)"
                  : "0 25px 50px -12px rgba(139, 92, 246, 0.1)",
            }}
            transition={{ type: "spring", stiffness: 300 }}
          >
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1">
                <label
                  htmlFor="linkedin-url"
                  className={`block text-sm font-medium mb-2 ${theme === "dark" ? "text-gray-300" : "text-gray-700"}`}
                >
                  LinkedIn Job Search URL
                </label>
                <div className="relative">
                  <Search
                    className={`absolute left-4 top-1/2 transform -translate-y-1/2 ${
                      theme === "dark" ? "text-gray-400" : "text-gray-500"
                    } w-5 h-5`}
                  />
                  <input
                    type="text"
                    id="linkedin-url"
                    placeholder="https://www.linkedin.com/jobs/search?..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleSearch()}
                    className={`w-full pl-12 pr-4 py-4 ${
                      theme === "dark"
                        ? "bg-white/10 border border-white/20 text-white placeholder-gray-400"
                        : "bg-white/50 border border-gray-300 text-gray-900 placeholder-gray-500"
                    } rounded-xl focus:ring-2 focus:ring-purple-500 focus:border-transparent text-lg transition-all`}
                  />
                </div>
              </div>
              <div className="flex items-end">
                <motion.button
                  whileHover={{
                    scale: 1.05,
                    boxShadow: "0 20px 25px -5px rgba(139, 92, 246, 0.3), 0 10px 10px -5px rgba(139, 92, 246, 0.2)",
                  }}
                  whileTap={{ scale: 0.95 }}
                  onClick={handleSearch}
                  disabled={isLoading}
                  className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 disabled:from-gray-600 disabled:to-gray-700 text-white px-8 py-4 rounded-xl font-semibold transition-all duration-300 flex items-center gap-2 text-lg shadow-lg hover:shadow-xl"
                >
                  {isLoading ? (
                    <>
                      <motion.div
                        className="w-5 h-5 border-2 border-white border-t-transparent rounded-full"
                        animate={{ rotate: 360 }}
                        transition={{ duration: 1, repeat: Number.POSITIVE_INFINITY, ease: "linear" }}
                      />
                      Searching...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-5 h-5" />
                      Find Jobs
                    </>
                  )}
                </motion.button>
              </div>
            </div>
          </motion.div>
        </div>

        {/* Results Section */}
        <AnimatePresence>
          {jobs.length > 0 && (
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -30 }}
              transition={{ duration: 0.5 }}
              className="mt-16"
            >
              <div className="flex items-center justify-between mb-8">
                <h2 className={`text-3xl font-bold ${theme === "dark" ? "text-white" : "text-gray-900"}`}>
                  Future Opportunities ({jobs.length})
                </h2>
                <div className={`text-sm ${theme === "dark" ? "text-gray-300" : "text-gray-600"}`}>
                  Page {currentPage} of {totalPages}
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {paginatedJobs.map((job, index) => (
                  <motion.div
                    key={job.id}
                    initial={{ opacity: 0, y: 50, rotateY: -15 }}
                    animate={{ opacity: 1, y: 0, rotateY: 0 }}
                    transition={{ duration: 0.5, delay: index * 0.1 }}
                    onClick={() => setExpandedJob(job)}
                    className={`group ${
                      theme === "dark"
                        ? "bg-gradient-to-br from-white/10 to-white/5 backdrop-blur-lg border border-white/10 hover:border-purple-400/50"
                        : "bg-white/70 backdrop-blur-lg border border-gray-200 hover:border-purple-300"
                    } rounded-2xl p-6 transition-all duration-300 shadow-xl hover:shadow-2xl cursor-pointer flex flex-col h-[420px]`}
                    style={{
                      transformStyle: "preserve-3d",
                      perspective: "1000px",
                      backfaceVisibility: "hidden",
                      willChange: "transform",
                      transform: "translateZ(0)",
                    }}
                    whileHover={{
                      y: -10,
                      rotateX: 5,
                      boxShadow:
                        theme === "dark"
                          ? "0 25px 50px -12px rgba(139, 92, 246, 0.25)"
                          : "0 25px 50px -12px rgba(139, 92, 246, 0.15)",
                    }}
                    onHoverStart={() => setHoveredCard(job.id)}
                    onHoverEnd={() => setHoveredCard(null)}
                  >
                    {/* Gradient accent bar */}

                    <div className="flex-1 flex flex-col">
                      <div className="flex items-start gap-4 mb-4">
                        <motion.img
                          src={job.logo}
                          alt={`${job.company} logo`}
                          className="w-14 h-14 rounded-xl object-cover"
                          whileHover={{ scale: 1.1, rotate: 5 }}
                          transition={{ type: "spring", stiffness: 300 }}
                          onError={(e) => {
                            (e.target as HTMLImageElement).src = "/placeholder-logo.jpg"
                          }}
                        />
                        <div className="flex-1">
                          <motion.h3
                            className={`text-xl font-bold ${
                              theme === "dark"
                                ? "text-white group-hover:text-cyan-300"
                                : "text-gray-900 group-hover:text-purple-600"
                            } mb-1 transition-colors`}
                            whileHover={{ x: 5 }}
                          >
                            {job.title}
                          </motion.h3>
                          <p className={`${theme === "dark" ? "text-purple-300" : "text-purple-600"} font-medium`}>
                            {job.company}
                          </p>
                          {job.location && (
                            <p className={`text-xs ${theme === "dark" ? "text-gray-400" : "text-gray-500"} mt-1`}>
                              📍 {job.location}
                            </p>
                          )}
                        </div>
                      </div>

                      <motion.p
                        className={`text-sm leading-relaxed mb-6 flex-1 overflow-hidden ${theme === "dark" ? "text-gray-300" : "text-gray-600"}`}
                        style={{
                          display: '-webkit-box',
                          WebkitLineClamp: 6,
                          WebkitBoxOrient: 'vertical',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis'
                        }}
                        initial={{ opacity: 1 }}
                        animate={{ opacity: hoveredCard === job.id ? 0.8 : 1 }}
                        transition={{ duration: 0.2 }}
                      >
                        {job.description}
                      </motion.p>

                      <div className={`text-xs ${theme === "dark" ? "text-purple-400" : "text-purple-600"} mb-4 font-medium flex items-center gap-1`}>
                        <Sparkles className="w-3 h-3" />
                        Click to view full details
                      </div>

                      <motion.div
                        className="flex gap-3 mt-auto"
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2 }}
                      >
                        <motion.button
                          whileHover={{
                            scale: 1.05,
                            boxShadow: "0 10px 25px -5px rgba(34, 197, 94, 0.3)",
                          }}
                          whileTap={{ scale: 0.95 }}
                          onClick={(e) => {
                            e.stopPropagation()
                            handleSendMessage(job.id)
                          }}
                          className="flex-1 bg-gradient-to-r from-green-500 to-emerald-500 hover:from-green-600 hover:to-emerald-600 text-white px-4 py-3 rounded-lg font-medium transition-all duration-300 flex items-center justify-center gap-2 shadow-lg"
                        >
                          <Mail className="w-4 h-4" />
                          Send Message
                        </motion.button>
                        <motion.button
                          whileHover={{
                            scale: 1.05,
                            boxShadow: "0 10px 25px -5px rgba(59, 130, 246, 0.3)",
                          }}
                          whileTap={{ scale: 0.95 }}
                          onClick={(e) => {
                            e.stopPropagation()
                            handleViewMessages(job.id)
                          }}
                          className="flex-1 bg-gradient-to-r from-blue-500 to-cyan-500 hover:from-blue-600 hover:to-cyan-600 text-white px-4 py-3 rounded-lg font-medium transition-all duration-300 flex items-center justify-center gap-2 shadow-lg"
                        >
                          <MessageCircle className="w-4 h-4" />
                          View Message
                        </motion.button>
                      </motion.div>
                    </div>
                  </motion.div>
                ))}
              </div>

              {/* Pagination */}
              {totalPages > 1 && (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 }}
                  className="flex items-center justify-center gap-2 mt-12"
                >
                  <motion.button
                    whileHover={{ scale: 1.1 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={() => setCurrentPage((prev) => Math.max(prev - 1, 1))}
                    disabled={currentPage === 1}
                    className={`p-3 rounded-xl transition-all duration-300 ${
                      theme === "dark"
                        ? "bg-white/10 hover:bg-white/20 text-white disabled:opacity-30"
                        : "bg-gray-200 hover:bg-gray-300 text-gray-700 disabled:opacity-30"
                    } disabled:cursor-not-allowed`}
                  >
                    <ChevronLeft className="w-5 h-5" />
                  </motion.button>

                  {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
                    <motion.button
                      key={page}
                      whileHover={{ scale: 1.1 }}
                      whileTap={{ scale: 0.95 }}
                      onClick={() => setCurrentPage(page)}
                      className={`w-12 h-12 rounded-xl font-semibold transition-all duration-300 ${
                        currentPage === page
                          ? "bg-gradient-to-r from-purple-600 to-pink-600 text-white shadow-lg"
                          : theme === "dark"
                            ? "bg-white/10 hover:bg-white/20 text-white"
                            : "bg-gray-200 hover:bg-gray-300 text-gray-700"
                      }`}
                    >
                      {page}
                    </motion.button>
                  ))}

                  <motion.button
                    whileHover={{ scale: 1.1 }}
                    whileTap={{ scale: 0.95 }}
                    onClick={() => setCurrentPage((prev) => Math.min(prev + 1, totalPages))}
                    disabled={currentPage === totalPages}
                    className={`p-3 rounded-xl transition-all duration-300 ${
                      theme === "dark"
                        ? "bg-white/10 hover:bg-white/20 text-white disabled:opacity-30"
                        : "bg-gray-200 hover:bg-gray-300 text-gray-700 disabled:opacity-30"
                    } disabled:cursor-not-allowed`}
                  >
                    <ChevronRight className="w-5 h-5" />
                  </motion.button>
                </motion.div>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        {/* Empty State */}
        <AnimatePresence>
          {jobs.length === 0 && !isLoading && (
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.8 }}
              transition={{ duration: 0.5 }}
              className="text-center py-20 mt-16"
            >
              <motion.div
                className="w-32 h-32 mx-auto mb-8 bg-gradient-to-r from-purple-500 to-pink-500 rounded-full flex items-center justify-center"
                animate={{
                  scale: [1, 1.1, 1],
                  rotate: [0, 10, -10, 0],
                }}
                transition={{
                  duration: 2,
                  repeat: Number.POSITIVE_INFINITY,
                  ease: "easeInOut",
                }}
              >
                <Rocket className="w-16 h-16 text-white" />
              </motion.div>
              <h3 className={`text-3xl font-bold ${theme === "dark" ? "text-white" : "text-gray-900"} mb-4`}>
                Ready for Your Future?
              </h3>
              <p className={`text-xl ${theme === "dark" ? "text-gray-300" : "text-gray-600"} max-w-md mx-auto mb-8`}>
                Enter a LinkedIn job search URL to discover cutting-edge opportunities
              </p>
              <div className={`text-sm ${theme === "dark" ? "text-gray-400" : "text-gray-500"}`}>
                FutureJobs AI - Connecting talent with tomorrow&apos;s innovations
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>

      {/* Footer */}
      <motion.footer
        initial={{ opacity: 0, y: 100 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.8, ease: "easeOut" }}
        className={`relative z-10 ${
          theme === "dark"
            ? "bg-black/20 backdrop-blur-lg border-t border-white/10"
            : "bg-white/70 backdrop-blur-lg border-t border-gray-200"
        } mt-20`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className={`text-center ${theme === "dark" ? "text-gray-400" : "text-gray-600"}`}>
            <p>&copy; 2025 FutureJobs AI. Connecting talent with tomorrow&apos;s opportunities.</p>
          </div>
        </div>
      </motion.footer>

      {/* Expanded Job Modal */}
      <AnimatePresence>
        {expandedJob && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setExpandedJob(null)}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4"
          >
            <motion.div
              initial={{ scale: 0.9, y: 50, opacity: 0 }}
              animate={{ scale: 1, y: 0, opacity: 1 }}
              exit={{ scale: 0.9, y: 50, opacity: 0 }}
              transition={{ type: "spring", damping: 25, stiffness: 300 }}
              onClick={(e) => e.stopPropagation()}
              className={`${
                theme === "dark"
                  ? "bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 border border-purple-500/30"
                  : "bg-white border border-purple-200"
              } rounded-3xl p-8 max-w-3xl w-full max-h-[90vh] overflow-y-auto shadow-2xl relative`}
            >
              {/* Close Button */}
              <motion.button
                whileHover={{ scale: 1.1, rotate: 90 }}
                whileTap={{ scale: 0.9 }}
                onClick={() => setExpandedJob(null)}
                className={`absolute top-6 right-6 p-2 rounded-full ${
                  theme === "dark"
                    ? "bg-white/10 hover:bg-white/20 text-white"
                    : "bg-gray-100 hover:bg-gray-200 text-gray-700"
                } transition-all duration-300`}
              >
                <X className="w-6 h-6" />
              </motion.button>

              {/* Job Header */}
              <div className="flex items-start gap-6 mb-8">
                <motion.img
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ type: "spring", delay: 0.2 }}
                  src={expandedJob.logo}
                  alt={`${expandedJob.company} logo`}
                  className="w-24 h-24 rounded-2xl object-cover shadow-lg"
                  onError={(e) => {
                    (e.target as HTMLImageElement).src = "/placeholder-logo.jpg"
                  }}
                />
                <div className="flex-1">
                  <motion.h2
                    initial={{ x: -20, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    transition={{ delay: 0.1 }}
                    className={`text-3xl font-bold ${
                      theme === "dark"
                        ? "bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent"
                        : "text-gray-900"
                    } mb-2`}
                  >
                    {expandedJob.title}
                  </motion.h2>
                  <motion.p
                    initial={{ x: -20, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    transition={{ delay: 0.15 }}
                    className={`text-xl font-semibold ${
                      theme === "dark" ? "text-purple-300" : "text-purple-600"
                    } mb-2`}
                  >
                    {expandedJob.company}
                  </motion.p>
                  {expandedJob.location && (
                    <motion.p
                      initial={{ x: -20, opacity: 0 }}
                      animate={{ x: 0, opacity: 1 }}
                      transition={{ delay: 0.2 }}
                      className={`flex items-center gap-2 ${
                        theme === "dark" ? "text-gray-400" : "text-gray-600"
                      }`}
                    >
                      📍 {expandedJob.location}
                    </motion.p>
                  )}
                  {expandedJob.companyWebsite && (
                    <motion.a
                      initial={{ x: -20, opacity: 0 }}
                      animate={{ x: 0, opacity: 1 }}
                      transition={{ delay: 0.25 }}
                      href={expandedJob.companyWebsite}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={`flex items-center gap-2 mt-2 ${
                        theme === "dark"
                          ? "text-cyan-400 hover:text-cyan-300"
                          : "text-blue-600 hover:text-blue-700"
                      } transition-colors`}
                    >
                      <ExternalLink className="w-4 h-4" />
                      Visit Company Website
                    </motion.a>
                  )}
                </div>
              </div>

              {/* Job Description */}
              <motion.div
                initial={{ y: 20, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ delay: 0.3 }}
                className="mb-8"
              >
                <h3
                  className={`text-xl font-bold ${
                    theme === "dark" ? "text-white" : "text-gray-900"
                  } mb-4 flex items-center gap-2`}
                >
                  <Sparkles className="w-5 h-5 text-purple-500" />
                  Job Description
                </h3>
                <p
                  className={`text-base leading-relaxed ${
                    theme === "dark" ? "text-gray-300" : "text-gray-700"
                  } whitespace-pre-line`}
                >
                  {expandedJob.description}
                </p>
              </motion.div>

              {/* Company Description */}
              {expandedJob.companyDescription && (
                <motion.div
                  initial={{ y: 20, opacity: 0 }}
                  animate={{ y: 0, opacity: 1 }}
                  transition={{ delay: 0.35 }}
                  className="mb-8"
                >
                  <h3
                    className={`text-xl font-bold ${
                      theme === "dark" ? "text-white" : "text-gray-900"
                    } mb-4 flex items-center gap-2`}
                  >
                    <Rocket className="w-5 h-5 text-purple-500" />
                    About the Company
                  </h3>
                  <p
                    className={`text-base leading-relaxed ${
                      theme === "dark" ? "text-gray-300" : "text-gray-700"
                    } whitespace-pre-line`}
                  >
                    {expandedJob.companyDescription}
                  </p>
                </motion.div>
              )}

              {/* Action Buttons */}
              <motion.div
                initial={{ y: 20, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ delay: 0.4 }}
                className="flex gap-4 pt-6 border-t border-purple-500/20"
              >
                <motion.button
                  whileHover={{
                    scale: 1.05,
                    boxShadow: "0 10px 25px -5px rgba(34, 197, 94, 0.4)",
                  }}
                  whileTap={{ scale: 0.95 }}
                  onClick={() => handleSendMessage(expandedJob.id)}
                  className="flex-1 bg-gradient-to-r from-green-500 to-emerald-500 hover:from-green-600 hover:to-emerald-600 text-white px-6 py-4 rounded-xl font-semibold transition-all duration-300 flex items-center justify-center gap-2 shadow-lg text-lg"
                >
                  <Mail className="w-5 h-5" />
                  Send Message
                </motion.button>
                <motion.button
                  whileHover={{
                    scale: 1.05,
                    boxShadow: "0 10px 25px -5px rgba(59, 130, 246, 0.4)",
                  }}
                  whileTap={{ scale: 0.95 }}
                  onClick={() => handleViewMessages(expandedJob.id)}
                  className="flex-1 bg-gradient-to-r from-blue-500 to-cyan-500 hover:from-blue-600 hover:to-cyan-600 text-white px-6 py-4 rounded-xl font-semibold transition-all duration-300 flex items-center justify-center gap-2 shadow-lg text-lg"
                >
                  <MessageCircle className="w-5 h-5" />
                  View Messages
                </motion.button>
              </motion.div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
