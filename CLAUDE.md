# Hugo Blog Todo List

## Project Overview

**Site**: holtonma.github.io  
**Framework**: Hugo (Static Site Generator)  
**Theme**: [PaperMod](https://github.com/adityatelange/hugo-PaperMod)  
**Hosting**: GitHub Pages with GitHub Actions  
**Deployment**: Automatic on push to `main` branch  

### Tech Stack
- **Hugo** v0.147.9+ (extended version)
- **PaperMod Theme** - Clean, fast, responsive blog theme
- **GitHub Actions** - CI/CD for automatic deployment
- **Git Submodules** - Theme management
- **Markdown** - Content authoring

### Key Features Enabled
- Dark/Light mode toggle
- Search functionality
- Social media integration
- Twitter Cards & Open Graph
- Custom share buttons
- Professional navigation
- Responsive design

## Post-Launch Tasks

Site tasks are tracked as GitHub issues: https://github.com/holtonma/holtonma.github.io/issues.
Open one there rather than adding a checklist item here.

### Analytics & SEO
- [x] Set up Google Analytics
  - [x] Create Google Analytics property for holtonma.github.io
  - [x] Get Measurement ID (G-3VHWR9KEC4)
  - [x] Configure GA4 tracking in hugo.toml
- [x] GA4 `toc_jump` event for table-of-contents clicks, with event-scoped dimensions `section_id`, `section_title`, `toc_source` (#1)
- Search Console sitemap and indexing: #3

### Content & Features
- Post ideas, reranker follow-ups, the FastEmbed + Qdrant content plan and home lab experiments: `docs/blog-ideas.md`
- RSS promotion, newsletter signup, comments: #6

### Technical Enhancements
- Twitter Card and Open Graph previews: #4
- Structured data (JSON-LD) validation: #5
- [ ] Consider adding search functionality enhancements

### Performance & Monitoring
- Uptime monitoring, Core Web Vitals, image loading: #7

## Deployment Issues Resolved ✅

### GitHub Pages Jekyll vs Hugo Conflict
**Issue**: GitHub Pages was intermittently running Jekyll instead of Hugo, causing posts to disappear randomly.

**Root Cause**: GitHub Pages defaults to Jekyll for any repository with markdown files. Even with custom Hugo workflows, it would sometimes override with automatic Jekyll builds.

**Solution**: 
1. Created `.github/workflows/blog_publish.yml` with proper Hugo workflow
2. Ensured GitHub Pages source is set to "GitHub Actions" in repository settings
3. Added `static/.nojekyll` file to disable Jekyll processing
4. Used `--cleanDestinationDir` flag in Hugo build for consistent deploys

**Key Files**:
- `.github/workflows/blog_publish.yml` - Custom Hugo deployment workflow
- `static/.nojekyll` - Disables Jekyll processing
- `.gitignore` - Excludes `public/` directory from version control

**Verification**: GitHub Pages UI should show "Deploy Hugo site to Pages workflow" as the source.

## Content Quality Framework

### Technical Content Standards
See `content-guidelines.md` for detailed guidance on creating credible, long-lasting, shareable technical content.

**Key principle**: Review all blog posts against the three pillars (Credibility, Long-Lasting, Shareable) before publishing.

**Quick reference checklist:**
- [ ] Credible: Evidence-based claims, transparent tradeoffs, clear definitions, concrete examples
- [ ] Long-lasting: Focus on concepts over vendor features, timeless analogies, decision frameworks
- [ ] Shareable: Compelling hooks, visual elements, actionable insights, fair but opinionated takes

## Completed ✅
- [x] Hugo site setup with PaperMod theme
- [x] About page with Publications and Patents
- [x] Four blog posts with hero images and AI-generated artwork
- [x] Twitter Card meta tags configured
- [x] GitHub Actions deployment workflow (Hugo, not Jekyll!)
- [x] Custom share buttons (removed Facebook/WhatsApp)
- [x] Professional navigation menu
- [x] Social media links with custom SVG icons
- [x] Resolved GitHub Pages Jekyll/Hugo deployment conflicts
- [x] Google Analytics 4 tracking implemented
- [x] Google Search Console verification configured
- [x] SEO optimizations (robots.txt, alt text, structured data)
- [x] Automatic pagination setup (10 posts per page default)
- [x] Technical content framework added to CLAUDE.md for guidance