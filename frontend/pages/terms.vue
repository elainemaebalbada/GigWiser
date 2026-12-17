
<template>
  <div class="legal-page">
    <header class="legal-header">
      <NuxtLink to="/register" class="back-link">
        < Back to Registration
      </NuxtLink>

        <NuxtLink to="/" class="brand">
        <img
            src="/images/gigwiser-logo.png"
            alt="GigWiser Logo"
            class="brand-logo"
        />
        </NuxtLink>
    </header>

    <main class="legal-container">
      <div class="legal-heading">
        <span class="eyebrow">GIGWISER POLICIES</span>
        <h1>Terms of Service</h1>
        <p class="updated">Last Updated: November 24, 2026</p>
      </div>

      <section>
        <h2>1. Acceptance of Terms</h2>
        <p>
          By creating an account or using GigWiser, you agree to follow
          these Terms of Service and our Privacy Policy. If you do not
          agree, you should not use the platform.
        </p>
      </section>

      <section>
        <h2>2. About GigWiser</h2>
        <p>
          GigWiser is a student gig and freelance marketplace that
          connects students and faculty who need services with students
          who offer them. Services may include graphic design,
          proofreading, basic tutoring, and other permitted creative
          or academic-adjacent work.
        </p>
      </section>

      <section>
        <h2>3. User Accounts</h2>
        <p>When creating an account, you agree to:</p>
        <ul>
          <li>Provide accurate and complete registration information.</li>
          <li>Keep your login credentials confidential.</li>
          <li>Use only your own account.</li>
          <li>Notify the platform administrator if you suspect unauthorized access.</li>
          <li>Keep your profile information updated.</li>
        </ul>
        <p>
          Users are responsible for activities performed through
          their accounts.
        </p>
      </section>

      <section>
        <h2>4. User Responsibilities</h2>
        <p>All users must:</p>
        <ul>
          <li>Communicate respectfully and professionally.</li>
          <li>Provide honest information about their services and requests.</li>
          <li>Respect the intellectual property of others.</li>
          <li>Avoid fraudulent, misleading, harmful, or illegal activities.</li>
          <li>Follow applicable school rules and academic integrity policies.</li>
        </ul>
        <p>
          GigWiser must not be used to request or provide academic
          cheating, plagiarism, impersonation, or work intended to
          misrepresent another person's academic performance.
        </p>
      </section>

      <section>
        <h2>5. Gig Listings and Bids</h2>
        <p>
          Clients may publish gig requests, while freelancers may submit
          bids describing their proposed services, prices, and timelines.
        </p>
        <p>
          Gig listings and bids may be reviewed by an administrator.
          Submitting a bid does not guarantee selection or the creation
          of a contract.
        </p>
        <p>
          Users must ensure that their listings and bids are accurate,
          appropriate, and within the platform's permitted scope.
        </p>
      </section>

      <section>
        <h2>6. Contracts and Payments</h2>
        <p>
          A contract is created when a client selects a freelancer and
          the required contract process is completed.
        </p>
        <p>
          Payment features may use sandbox or testing transactions
          during development and demonstration. Payment and funding
          statuses displayed in GigWiser must not be treated as proof
          of a completed bank transfer.
        </p>
        <p>
          Payout records may be updated manually by an administrator.
          Users should rely on verified transaction information and
          official payment confirmations.
        </p>
      </section>

      <section>
        <h2>7. Communication and Deliverables</h2>
        <p>
          Users may communicate through the contract-specific Gig
          Ticket Thread. Freelancers may submit deliverables through
          external links, such as Google Drive.
        </p>
        <p>
          Users are responsible for ensuring that submitted links
          work and that shared files are appropriate and accessible
          to the intended recipient.
        </p>
      </section>

      <section>
        <h2>8. Account Suspension and Termination</h2>
        <p>
          GigWiser administrators may review, restrict, suspend, or
          terminate accounts involved in fraudulent activity, policy
          violations, abusive behavior, or misuse of the platform.
        </p>
      </section>

      <section>
        <h2>9. Platform Availability</h2>
        <p>
          GigWiser is a student project and may undergo maintenance,
          updates, testing, or temporary service interruptions.
          The platform does not guarantee uninterrupted availability
          or error-free operation.
        </p>
      </section>

      <section>
        <h2>10. Changes to These Terms</h2>
        <p>
          These Terms of Service may be updated when platform features
          or policies change. Users may be asked to review and accept
          an updated version.
        </p>
      </section>

      <section>
        <h2>11. Contact and Questions</h2>
        <p>
          For questions or concerns about these terms, contact the
          GigWiser platform administrator through the designated
          project contact channel.
        </p>
      </section>

      <footer class="legal-footer">
        <NuxtLink to="/privacy">Read our Privacy Policy →</NuxtLink>
        <p>© 2026 GigWiser. All rights reserved.</p>
      </footer>
    </main>
  </div>
</template>

<style scoped>
.legal-page {
  display: flow-root;
  min-height: 100vh;
  background:
    radial-gradient(ellipse at 15% 15%, rgba(59, 130, 246, 0.25), transparent 42%),
    radial-gradient(ellipse at 85% 85%, rgba(37, 99, 235, 0.22), transparent 45%),
    linear-gradient(135deg, #101d3b 0%, #172b52 50%, #1e3a6d 100%);
  color: #263247;
  font-family: 'Inter', 'Plus Jakarta Sans', sans-serif;
}

.legal-header {
  height: 76px;
  padding: 0 8%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ffffff;
  border-bottom: 1px solid #e8edf3;
}

.back-link {
  color: #64748b;
  font-size: 13px;
  text-decoration: none;
}

.brand {
  display: flex;
  align-items: center;
  text-decoration: none;
}

.brand-logo {
  width: 150px;
  height: auto;
  object-fit: contain;
}

.legal-container {
  width: min(820px, 90%);
  margin: 55px auto;
  padding: 48px 55px;
  background: #ffffff;
  border: 1px solid #e8edf3;
  border-radius: 14px;
  box-shadow: 0 8px 30px rgba(15, 23, 42, 0.04);
}

.legal-heading {
  margin-bottom: 38px;
  padding-bottom: 28px;
  border-bottom: 1px solid #e8edf3;
}

.eyebrow {
  color: #2563eb;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 1.5px;
}

h1 {
  margin: 12px 0 8px;
  color: #172554;
  font-size: 34px;
  font-weight: 800;
}

.updated {
  color: #94a3b8;
  font-size: 12px;
}

section {
  margin-bottom: 30px;
}

section h2 {
  margin-bottom: 12px;
  color: #1e293b;
  font-size: 17px;
  font-weight: 700;
}

section p,
section li {
  color: #64748b;
  font-size: 13px;
  line-height: 1.9;
}

section ul {
  padding-left: 22px;
  margin: 10px 0;
}

.legal-footer {
  margin-top: 40px;
  padding-top: 24px;
  border-top: 1px solid #e8edf3;
  text-align: center;
}

.legal-footer a {
  color: #2563eb;
  font-size: 13px;
  font-weight: 600;
  text-decoration: none;
}

.legal-footer p {
  margin-top: 18px;
  color: #94a3b8;
  font-size: 11px;
}

@media (max-width: 600px) {
  .legal-header {
    padding: 0 5%;
  }

  .legal-container {
    width: 92%;
    margin: 25px auto;
    padding: 30px 22px;
  }

  h1 {
    font-size: 27px;
  }
}
</style>