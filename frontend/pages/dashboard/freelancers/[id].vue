<script setup lang="ts">
import DashboardLayout from '~/components/layout/DashboardLayout.vue'


definePageMeta({
  middleware: 'auth',
  roles: ['client']
})


interface Freelancer {
  user_id: number
  full_name: string
  username: string | null
  bio: string | null
  location: string | null
  profile_picture_url: string | null
  skills: string[]
  province_name: string | null
  city_name: string | null
}


interface PortfolioItem {
  id: number
  user_id: number
  title: string
  description: string | null
  file_url: string
  created_at: string
}


const route = useRoute()
const router = useRouter()
const { api } = useApi()


const freelancer = ref<Freelancer | null>(null)
const portfolio = ref<PortfolioItem[]>([])


const loading = ref(true)
const errorMessage = ref('')


const freelancerId = computed(() => {
  const id = Number(route.params.id)
  return Number.isInteger(id) && id > 0 ? id : null
})


const locationLabel = computed(() => {
  if (!freelancer.value) return ''


  const parts = [
    freelancer.value.city_name,
    freelancer.value.province_name
  ].filter(Boolean)


  return parts.length
    ? [...new Set(parts)].join(', ')
    : freelancer.value.location || 'Location not provided'
})


function getInitials(name: string) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map(part => part.charAt(0).toUpperCase())
    .join('')
}


function isImageFile(url: string) {
  return /\.(jpg|jpeg|png|webp)(\?.*)?$/i.test(url)
}


function isPdfFile(url: string) {
  return /\.pdf(\?.*)?$/i.test(url)
}


function formatDate(value: string) {
  if (!value) return 'Date unavailable'


  const date = new Date(value)


  if (Number.isNaN(date.getTime())) {
    return 'Date unavailable'
  }


  return new Intl.DateTimeFormat('en-PH', {
    month: 'long',
    day: 'numeric',
    year: 'numeric',
    timeZone: 'Asia/Manila'
  }).format(date)
}


async function fetchFreelancerDetails() {
  if (!freelancerId.value) {
    errorMessage.value = 'Invalid freelancer ID.'
    loading.value = false
    return
  }


  loading.value = true
  errorMessage.value = ''


  try {
    const [profileResult, portfolioResult] = await Promise.all([
      api<Freelancer>(
        `/api/profiles/freelancers/${freelancerId.value}`
      ),
      api<PortfolioItem[]>(
        `/api/profiles/freelancers/${freelancerId.value}/portfolio`
      )
    ])


    freelancer.value = profileResult
    portfolio.value = portfolioResult
  } catch (error: any) {
    console.error('Failed to load freelancer details:', error)


    freelancer.value = null
    portfolio.value = []


    const statusCode = error?.response?.status


    if (statusCode === 404) {
      errorMessage.value =
        'This freelancer or their profile could not be found.'
    } else if (statusCode === 401 || statusCode === 403) {
      errorMessage.value =
        'You are not authorized to view this freelancer profile.'
    } else {
      errorMessage.value =
        error?.data?.detail ||
        'Unable to load freelancer details. Please try again.'
    }
  } finally {
    loading.value = false
  }
}


function goBack() {
  router.push('/dashboard/freelancers')
}


onMounted(fetchFreelancerDetails)
</script>


<template>
  <DashboardLayout
    title="Freelancer Profile"
    description="View profile details and work samples."
  >
    <div class="freelancer-detail-page">


      <!-- Back Navigation -->
      <button class="back-button" @click="goBack">
        <span class="back-icon" aria-hidden="true">&lt;</span>
        Back to Freelancers
      </button>


      <!-- Loading -->
      <div v-if="loading" class="state-card">
        <div class="loading-spinner"></div>
        <p>Loading freelancer profile...</p>
      </div>


      <!-- Error -->
      <div v-else-if="errorMessage" class="state-card error-state">
        <div class="state-icon">!</div>
        <h3>Unable to Load Profile</h3>
        <p>{{ errorMessage }}</p>


        <div class="state-actions">
          <button class="primary-button" @click="fetchFreelancerDetails">
            Try Again
          </button>


          <button class="secondary-button" @click="goBack">
            Back to Freelancers
          </button>
        </div>
      </div>


      <template v-else-if="freelancer">


        <!-- Profile Information Heading -->
        <div class="page-section-heading">
          <span class="section-eyebrow">PROFILE INFORMATION</span>
          <h2>Freelancer Profile</h2>
          <p>Personal details and introduction.</p>
        </div>


        <!-- Profile and Skills -->
        <div class="profile-skills-grid">


          <!-- Freelancer Profile -->
          <section class="profile-card">
            <div class="profile-main">
              <div class="profile-avatar">
                <img
                  v-if="freelancer.profile_picture_url"
                  :src="freelancer.profile_picture_url"
                  :alt="freelancer.full_name"
                />


                <span v-else>
                  {{ getInitials(freelancer.full_name) }}
                </span>
              </div>


              <div class="profile-identity">
                <h1>{{ freelancer.full_name }}</h1>


                <p v-if="freelancer.username" class="username">
                  @{{ freelancer.username }}
                </p>


                <div class="profile-location">
                  <svg
                    class="location-icon"
                    xmlns="http://www.w3.org/2000/svg"
                    width="16"
                    height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" />
                    <circle cx="12" cy="10" r="2.5" />
                  </svg>


                  <span>{{ locationLabel }}</span>
                </div>
              </div>
            </div>


            <div class="profile-divider"></div>


            <div class="profile-bio">
              <h3>About</h3>


              <p v-if="freelancer.bio">
                {{ freelancer.bio }}
              </p>


              <p v-else class="muted-text">
                This freelancer has not added a bio yet.
              </p>
            </div>
          </section>


          <!-- Skills -->
          <section class="content-section skills-section">
            <div class="section-heading">
              <div>
                <span class="section-eyebrow">EXPERTISE</span>
                <h2>Skills</h2>
                <p>Listed skills and expertise.</p>
              </div>


              <span class="item-count">
                {{ freelancer.skills?.length || 0 }}
                {{ freelancer.skills?.length === 1 ? 'skill' : 'skills' }}
              </span>
            </div>


            <div v-if="freelancer.skills?.length" class="skills-list">
              <span
                v-for="(skill, index) in freelancer.skills"
                :key="`${skill}-${index}`"
                class="skill-tag"
              >
                {{ skill }}
              </span>
            </div>


            <div v-else class="empty-inline">
              No skills have been added to this profile yet.
            </div>
          </section>


        </div>


        <!-- Portfolio -->
        <section class="content-section portfolio-section">
          <div class="section-heading">
            <div>
              <span class="section-eyebrow">WORK SAMPLES</span>
              <h2>Portfolio</h2>
              <p>Projects and files shared by this freelancer.</p>
            </div>


            <span class="item-count">
              {{ portfolio.length }}
              {{ portfolio.length === 1 ? 'item' : 'items' }}
            </span>
          </div>


          <div v-if="portfolio.length" class="portfolio-grid">
            <article
              v-for="item in portfolio"
              :key="item.id"
              class="portfolio-card"
            >
              <a
                class="portfolio-preview"
                :href="item.file_url"
                target="_blank"
                rel="noopener noreferrer"
                :aria-label="`Open ${item.title}`"
              >
                <img
                  v-if="isImageFile(item.file_url)"
                  :src="item.file_url"
                  :alt="item.title"
                  class="portfolio-image"
                />


                <div v-else-if="isPdfFile(item.file_url)" class="file-preview">
                  <span class="file-icon">PDF</span>
                  <span>View document</span>
                </div>


                <div v-else class="file-preview">
                  <span class="file-icon generic-file">FILE</span>
                  <span>Open portfolio file</span>
                </div>
              </a>


              <div class="portfolio-info">
                <h3>{{ item.title }}</h3>


                <p v-if="item.description">
                  {{ item.description }}
                </p>


                <p v-else class="muted-text">
                  No description provided.
                </p>


                <div class="portfolio-footer">
                  <span>{{ formatDate(item.created_at) }}</span>


                  <a
                    :href="item.file_url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="open-file-link"
                  >
                    Open file ↗
                  </a>
                </div>
              </div>
            </article>
          </div>


          <div v-else class="empty-portfolio">
            <div class="empty-portfolio-icon">▤</div>
            <h3>No Portfolio Items Yet</h3>
            <p>
              This freelancer has not uploaded any portfolio work yet.
            </p>
          </div>
        </section>


      </template>
    </div>
  </DashboardLayout>
</template>


<style scoped>
.freelancer-detail-page {
  max-width: 1200px;
  margin: 0 auto;
  padding-bottom: 40px;
  font-family: 'Inter', sans-serif;
}


/* Back Navigation */
.back-button {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  margin-bottom: 22px;
  padding: 10px 0;
  border: none;
  background: transparent;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: color 0.2s ease;
}


.back-button:hover {
  color: #2563eb;
}


.back-icon {
  font-size: 16px;
  font-weight: 400;
  line-height: 1;
}


/* Profile Information Heading */
.page-section-heading {
  margin-bottom: 20px;
}


.section-eyebrow {
  display: block;
  color: #6480a5;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 1.3px;
}


.page-section-heading h2 {
  margin: 5px 0 4px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 20px;
  font-weight: 700;
  line-height: 1.4;
}


.page-section-heading p {
  margin: 0;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 14px;
  font-weight: 400;
  line-height: 1.5;
}


/* Profile and Skills Layout */
.profile-skills-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(280px, 0.85fr);
  align-items: stretch;
  gap: 22px;
}


.profile-card,
.content-section,
.state-card {
  background: #ffffff;
  border: 1px solid #e5ebf3;
  border-radius: 14px;
  box-shadow: 0 4px 16px rgba(35, 61, 99, 0.035);
}


.profile-card {
  padding: 26px;
}


.section-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 20px;
}


.section-heading h2 {
  margin: 5px 0 4px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 16px;
  font-weight: 700;
}


.section-heading p {
  margin: 0;
  color: #64748b;
  font-family: 'Inter', sans-serif;
  font-size: 12px;
  line-height: 1.5;
}


/* Freelancer Profile */
.profile-main {
  display: flex;
  align-items: center;
  gap: 20px;
}


.profile-avatar {
  width: 94px;
  height: 94px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  border-radius: 50%;
  background: #e6eef9;
  color: #315b91;
  font-size: 30px;
  font-weight: 800;
}


.profile-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}


.profile-identity h1 {
  margin: 0 0 4px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 20px;
  font-weight: 700;
  overflow-wrap: anywhere;
}


.username {
  margin: 0;
  color: #71829a;
  font-size: 13px;
}


.profile-location {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-top: 10px;
  color: #63748d;
  font-size: 12px;
}


.location-icon {
  flex-shrink: 0;
}


.profile-divider {
  height: 1px;
  margin: 23px 0;
  background: #edf0f5;
}


.profile-bio h3 {
  margin: 0 0 8px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 14px;
  font-weight: 700;
}


.profile-bio p {
  margin: 0;
  color: #64748b;
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-line;
  overflow-wrap: anywhere;
}


.muted-text {
  color: #9aa7b8 !important;
}


/* Skills */
.skills-section {
  margin: 0;
  padding: 26px;
}


.item-count {
  flex-shrink: 0;
  padding: 6px 10px;
  border-radius: 7px;
  background: #edf3fb;
  color: #496b99;
  font-size: 11px;
  font-weight: 700;
}


.skills-list {
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 9px;
}


.skill-tag {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  padding: 8px 12px;
  border: 1px solid #bfdbfe;
  border-radius: 8px;
  background: #eff6ff;
  color: #2563eb;
  font-size: 12px;
  font-weight: 600;
  overflow-wrap: anywhere;
}


.empty-inline {
  padding: 18px 12px;
  border: 1px dashed #dce4ee;
  border-radius: 9px;
  color: #8795a8;
  font-size: 12px;
  line-height: 1.5;
  text-align: center;
}


/* Portfolio */
.portfolio-section {
  margin-top: 22px;
  padding: 26px;
}


.portfolio-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}


.portfolio-card {
  overflow: hidden;
  border: 1px solid #e7edf5;
  border-radius: 12px;
  background: #ffffff;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}


.portfolio-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 9px 22px rgba(35, 61, 99, 0.08);
}


.portfolio-preview {
  display: flex;
  height: 210px;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: #f1f5fa;
  text-decoration: none;
}


.portfolio-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s ease;
}


.portfolio-card:hover .portfolio-image {
  transform: scale(1.025);
}


.file-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  color: #6d809a;
  font-size: 13px;
  font-weight: 600;
}


.file-icon {
  display: flex;
  width: 62px;
  height: 72px;
  align-items: center;
  justify-content: center;
  border-radius: 9px;
  background: #fcecec;
  color: #b94c4c;
  font-size: 16px;
  font-weight: 900;
}


.generic-file {
  background: #e8eff9;
  color: #52739f;
}


.portfolio-info {
  padding: 18px;
}


.portfolio-info h3 {
  margin: 0 0 8px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 15px;
  font-weight: 700;
  overflow-wrap: anywhere;
}


.portfolio-info > p {
  min-height: 40px;
  margin: 0;
  color: #718096;
  font-size: 12px;
  line-height: 1.6;
  overflow-wrap: anywhere;
}


.portfolio-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 17px;
  padding-top: 12px;
  border-top: 1px solid #edf0f5;
  color: #94a1b2;
  font-size: 11px;
}


.open-file-link {
  color: #416b9f;
  font-size: 12px;
  font-weight: 700;
  text-decoration: none;
}


.open-file-link:hover {
  text-decoration: underline;
}


.empty-portfolio {
  padding: 42px 20px;
  border: 1px dashed #dce4ee;
  border-radius: 12px;
  text-align: center;
}


.empty-portfolio-icon {
  margin-bottom: 12px;
  color: #9aabc1;
  font-size: 34px;
}


.empty-portfolio h3 {
  margin: 0 0 8px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 16px;
  font-weight: 700;
}


.empty-portfolio p {
  margin: 0;
  color: #8795a8;
  font-size: 13px;
}


/* Loading and Error */
.state-card {
  display: flex;
  min-height: 260px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 35px;
  text-align: center;
}


.state-card h3 {
  margin: 14px 0 7px;
  color: #172b52;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
}


.state-card p {
  max-width: 480px;
  margin: 0;
  color: #8492a5;
  font-size: 13px;
  line-height: 1.6;
}


.loading-spinner {
  width: 35px;
  height: 35px;
  border: 3px solid #e3ebf5;
  border-top-color: #5279aa;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}


@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}


.state-icon {
  display: flex;
  width: 42px;
  height: 42px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #fff0f0;
  color: #c45b5b;
  font-size: 22px;
  font-weight: 800;
}


.state-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 20px;
}


.primary-button,
.secondary-button {
  padding: 10px 17px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}


.primary-button {
  border: 1px solid #315d91;
  background: #315d91;
  color: #ffffff;
}


.secondary-button {
  border: 1px solid #dce4ee;
  background: #ffffff;
  color: #52657f;
}


/* Responsive */
@media (max-width: 900px) {
  .profile-skills-grid {
    grid-template-columns: 1fr;
  }
}


@media (max-width: 700px) {
  .profile-card,
  .skills-section,
  .portfolio-section {
    padding: 21px;
  }


  .profile-main {
    align-items: flex-start;
    gap: 16px;
  }


  .profile-avatar {
    width: 78px;
    height: 78px;
    font-size: 25px;
  }


  .profile-identity h1 {
    font-size: 20px;
  }


  .portfolio-grid {
    grid-template-columns: 1fr;
  }
}


@media (max-width: 450px) {
  .profile-main {
    flex-direction: column;
  }


  .section-heading {
    flex-direction: column;
  }
}
</style>