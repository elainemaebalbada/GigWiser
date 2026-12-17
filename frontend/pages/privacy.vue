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
        <h1>Privacy Policy</h1>
        <p class="updated">Last Updated: November 24, 2026</p>
      </div>

      <section>
        <h2>1. Introduction</h2>
        <p>
          GigWiser respects the privacy of its users. This Privacy Policy
          explains how information is collected, used, stored, and
          protected when you access or use the platform.
        </p>
      </section>

      <section>
        <h2>2. Information We Collect</h2>
        <p>Depending on the features you use, GigWiser may collect:</p>
        <ul>
          <li><strong>Account Information:</strong> Full name, username, email address, and password credentials.</li>
          <li><strong>Profile Information:</strong> Profile details, location information, and portfolio links or assets.</li>
          <li><strong>Gig Information:</strong> Gig descriptions, service details, bids, and project requests.</li>
          <li><strong>Contract Information:</strong> Contract details, deliverable links, and communication records in Gig Ticket Threads.</li>
          <li><strong>Payment Information:</strong> Payment status, transaction references, and payout records.</li>
          <li><strong>Technical Information:</strong> Information needed to operate, secure, and troubleshoot the platform.</li>
        </ul>
      </section>

      <section>
        <h2>3. How We Use Your Information</h2>
        <p>Information may be used to:</p>
        <ul>
          <li>Create and manage user accounts.</li>
          <li>Authenticate users and manage account access.</li>
          <li>Display profiles, gig listings, and bids.</li>
          <li>Facilitate contracts and project communication.</li>
          <li>Record payment and payout statuses.</li>
          <li>Send relevant platform notifications.</li>
          <li>Maintain platform security and improve its functionality.</li>
        </ul>
      </section>

      <section>
        <h2>4. Password and Account Security</h2>
        <p>
          Passwords are stored using secure password hashing rather
          than being stored as plain text. Users are responsible for
          protecting their login credentials and reporting suspected
          unauthorized access.
        </p>
      </section>

      <section>
        <h2>5. Information Sharing</h2>
        <p>
          GigWiser does not intend to sell personal information.
          Certain information may be visible to other users when
          necessary for marketplace functions, such as displaying
          freelancer profiles, gig listings, bids, and contract details.
        </p>
        <p>
          Information may also be processed through third-party
          services used by the platform, such as authentication,
          payment processing, address lookup, notifications, and
          file storage providers, where those integrations are enabled.
        </p>
      </section>

      <section>
        <h2>6. Data Storage and Retention</h2>
        <p>
          Account and marketplace records may be stored in the
          platform's database. Uploaded portfolio assets may be
          stored using supported object storage services.
        </p>
        <p>
          Information may be retained as long as necessary for
          platform operations, security, recordkeeping, or other
          legitimate project requirements.
        </p>
      </section>

      <section>
        <h2>7. Cookies and Technical Data</h2>
        <p>
          GigWiser may use browser storage, cookies, or caching
          technologies to support authentication, remember
          preferences, improve performance, and maintain platform
          functionality.
        </p>
      </section>

      <section>
        <h2>8. Data Protection</h2>
        <p>
          Reasonable technical and organizational measures are used
          to protect user information from unauthorized access,
          alteration, disclosure, or loss. However, no online
          platform can guarantee absolute security.
        </p>
      </section>

      <section>
        <h2>9. User Rights and Requests</h2>
        <p>
          Subject to applicable laws and platform requirements,
          users may request access to, correction of, or deletion
          of their personal information.
        </p>
        <p>
          Requests may be submitted to the GigWiser platform
          administrator through the designated project contact
          channel.
        </p>
      </section>

      <section>
        <h2>10. Third-Party Services</h2>
        <p>
          GigWiser may integrate with external services to provide
          certain features. These services have their own privacy
          policies and terms. Users should review those policies
          when interacting with third-party services.
        </p>
      </section>

      <section>
        <h2>11. Changes to This Policy</h2>
        <p>
          This Privacy Policy may be updated when the platform's
          features, integrations, or data practices change.
          Users may be asked to review and accept a revised version.
        </p>
      </section>

      <section>
        <h2>12. Contact and Questions</h2>
        <p>
          For privacy-related questions or requests, contact the
          GigWiser platform administrator through the designated
          project contact channel.
        </p>
      </section>

      <footer class="legal-footer">
        <NuxtLink to="/terms">Read our Terms of Service →</NuxtLink>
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