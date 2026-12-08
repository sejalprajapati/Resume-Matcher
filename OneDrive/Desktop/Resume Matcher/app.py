
import os
from io import BytesIO

import pandas as pd

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session, send_file
)

from utils.resume_parser import (
    extract_text,
    extract_candidate_details
)

from utils.matcher import calculate_match


app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY", "development-key-change-before-deployment"
)

app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
MAX_RESUMES = 100


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():

    job_description = request.form.get(
        "job_description", ""
    ).strip()

    resumes = request.files.getlist("resumes")

    if not job_description:
        flash("Please enter a job description.")
        return redirect(url_for("index"))

    resumes = [
        resume for resume in resumes
        if resume and resume.filename
    ]

    if not resumes:
        flash("Please upload at least one resume.")
        return redirect(url_for("index"))

    if len(resumes) > MAX_RESUMES:
        flash("Maximum 100 resumes allowed per batch.")
        return redirect(url_for("index"))

    results = []
    errors = []

    for resume_file in resumes:

        filename = resume_file.filename

        if not allowed_file(filename):
            errors.append(
                f"{filename}: Unsupported file format"
            )
            continue

        try:
            resume_text = extract_text(
                resume_file, filename
            )

            details = extract_candidate_details(
                resume_text
            )

            match = calculate_match(
                resume_text,
                job_description,
                details["experience"]
            )

            candidate = {
                "filename": filename,
                **details,
                **match
            }

            results.append(candidate)

        except Exception as error:
            errors.append(
                f"{filename}: {str(error)}"
            )

    results.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    for index, candidate in enumerate(results, start=1):
        candidate["rank"] = index

    session["results"] = results
    session["errors"] = errors

    return redirect(url_for("results"))


@app.route("/results")
def results():

    candidates = session.get("results", [])
    errors = session.get("errors", [])

    if not candidates:
        flash("Please analyze resumes first.")
        return redirect(url_for("index"))

    average_score = round(
        sum(c["match_score"] for c in candidates)
        / len(candidates), 2
    )

    high_matches = sum(
        1 for c in candidates
        if c["match_score"] >= 75
    )

    return render_template(
        "results.html",
        candidates=candidates,
        errors=errors,
        average_score=average_score,
        high_matches=high_matches
    )


@app.route("/export/csv")
def export_csv():

    candidates = session.get("results", [])

    if not candidates:
        return redirect(url_for("index"))

    df = pd.DataFrame([
        {
            "Rank": c["rank"],
            "Candidate": c["name"],
            "Email": c["email"],
            "Phone": c["phone"],
            "Experience": c["experience"],
            "Overall Match": c["match_score"],
            "Semantic Match": c["semantic_score"],
            "Skill Match": c["skill_score"],
            "Matched Skills": ", ".join(c["matched_skills"]),
            "Missing Skills": ", ".join(c["missing_skills"])
        }
        for c in candidates
    ])

    output = BytesIO()
    df.to_csv(output, index=False, encoding="utf-8-sig")
    output.seek(0)

    return send_file(
        output,
        mimetype="text/csv",
        as_attachment=True,
        download_name="candidate_ranking.csv"
    )


@app.route("/export/excel")
def export_excel():

    candidates = session.get("results", [])

    if not candidates:
        return redirect(url_for("index"))

    df = pd.DataFrame([
        {
            "Rank": c["rank"],
            "Candidate": c["name"],
            "Email": c["email"],
            "Phone": c["phone"],
            "Experience": c["experience"],
            "Overall Match": c["match_score"],
            "Semantic Match": c["semantic_score"],
            "Skill Match": c["skill_score"],
            "Experience Match": c["experience_score"],
            "Matched Skills": ", ".join(c["matched_skills"]),
            "Missing Skills": ", ".join(c["missing_skills"])
        }
        for c in candidates
    ])

    output = BytesIO()

    with pd.ExcelWriter(
        output, engine="openpyxl"
    ) as writer:
        df.to_excel(
            writer,
            index=False,
            sheet_name="Candidate Ranking"
        )

    output.seek(0)

    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="candidate_ranking.xlsx"
    )


@app.errorhandler(413)
def file_too_large(error):
    flash("Upload size exceeded. Maximum total size is 30 MB.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
