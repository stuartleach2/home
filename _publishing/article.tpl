<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    $metadata
  <script defer src="scripts/site-metrics.js"></script>
    <link href="https://maxcdn.bootstrapcdn.com/bootstrap/4.5.2/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/bootstrap-icons/1.10.0/font/bootstrap-icons.min.css" rel="stylesheet">
    <style>
        body { background-color: #f7f7f7; }
        .container { padding: 20px; }
        .blog-img { width: 100%; max-width: 800px; height: auto; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,.1); }
        .blog-post { background-color: white; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,.1); padding: 20px; margin-bottom: 30px; }
        .blog-post-title { font-size: 2rem; color: #6f42c1; }
        .blog-post-meta { font-size: .9rem; color: #666; }
        .back-link { display: inline-block; margin-bottom: 20px; color: #6f42c1; text-decoration: none; font-size: 1rem; }
        .back-link:hover { text-decoration: underline; }
        footer { background-color: #6f42c1; color: white; padding: 20px 0; }
        .social-links a { color: white; margin: 0 10px; font-size: 1.2em; text-decoration: none; }
        blockquote { border-left: 4px solid #6f42c1; padding-left: 15px; margin: 20px 0; color: #555; font-style: italic; }
        blockquote p { margin-bottom: 0; }
        .blog-caption { max-width: 800px; margin: -10px 0 20px; color: #666; font-size: .9rem; font-style: italic; }
        .blog-post .h3 { margin-top: 2.5rem; }
        .blog-post figure { margin: 2.5rem auto; max-width: 800px; text-align: center; }
        .blog-post .portrait { max-width: 480px; }
        .blog-post .group { max-width: none; }
        .group > div { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 20px; align-items: center; }
        .blog-img { margin-bottom: 0; }
        .blog-caption { margin: 12px auto 0; }
        @media (max-width: 767px) {
            .blog-post figure { margin: 2rem auto; }
            .group > div { grid-auto-flow: row; grid-template-columns: minmax(0, 1fr); }
            .navbar-brand { font-size: min(5.2vw, 1.25rem); }
        }
    </style>
  <link rel="stylesheet" href="dist/css/accessibility.css">
</head>
<body>
  <a class="skip-link" href="#main-content">Skip to main content</a>
    <header class="text-black text-center py-4">
        <nav class="navbar navbar-expand-lg navbar-dark fixed-top" style="background-color: #6f42c1;">
            <a class="navbar-brand" href="index.html">Stuart Leach Photography</a>
            <button class="navbar-toggler" type="button" data-toggle="collapse" data-target="#navbarNav" aria-controls="navbarNav" aria-expanded="false" aria-label="Toggle navigation"><span class="navbar-toggler-icon"></span></button>
            <div class="collapse navbar-collapse" id="navbarNav">
                <ul class="navbar-nav ml-auto">
                    <li class="nav-item"><a class="nav-link" href="index.html">Home</a></li>
                    <li class="nav-item"><a class="nav-link" href="gallery.html">Gallery</a></li>
                    <li class="nav-item"><a class="nav-link" href="atlas.html">Atlas</a></li>
                    <li class="nav-item"><a class="nav-link" href="blog.html">Blog</a></li>
                    <li class="nav-item"><a class="nav-link" href="tech.html">Learning</a></li>
                    <li class="nav-item"><a class="nav-link" href="about.html">About</a></li>
                    <li class="nav-item"><a class="nav-link" href="contact.html">Contact</a></li>
                </ul>
            </div>
        </nav>
    </header>
    <main id="main-content" tabindex="-1">
    <div class="container mt-5 pt-5">
        <a href="blog.html" class="back-link"><i class="bi bi-arrow-left"></i> Back to Blog</a>
        <div class="blog-post">
            $article
            <p><i>– Stuart Leach</i></p>
        </div>
    </div>
    </main>
    <footer class="text-center">
        <div class="social-links">
            <a href="https://www.instagram.com/stuartleach2" target="_blank"><i class="bi bi-instagram"></i> Instagram</a>
            <a href="https://www.threads.net/@stuartleach2" target="_blank"><i class="bi bi-threads"></i> Threads</a>
        </div>
        <p>&copy; $year Stuart Leach. All rights reserved. · <a href="privacy.html" style="color:inherit;text-decoration:underline">Privacy</a></p>
        <p>Special thanks to Bootstrap for providing design templates and to ChatGPT for assistance in content creation.</p>
    </footer>
    <script src="https://ajax.googleapis.com/ajax/libs/jquery/3.5.1/jquery.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/popper.js/1.16.0/umd/popper.min.js"></script>
    <script src="https://maxcdn.bootstrapcdn.com/bootstrap/4.5.2/js/bootstrap.min.js"></script>
</body>
</html>
