import os
import sys
import csv
import json
import asyncio
from typing import List, Dict, Any, Tuple, Literal
from pydantic import BaseModel
from google import genai

class CriterionEvaluation(BaseModel):
    rating: Literal["Weak", "Moderate", "Strong"]
    excerpt: str

class CompanyEvaluation(BaseModel):
    c3: CriterionEvaluation
    c4: CriterionEvaluation
    c5: CriterionEvaluation
    c6: CriterionEvaluation
    c7: CriterionEvaluation
    c8: CriterionEvaluation
    email_hook: str

async def determine_working_model(client: genai.Client, proposed_model: str) -> str:
    models = [proposed_model, "gemini-1.5-pro", "gemini-2.0-flash", "gemini-1.5-flash"]
    for m in models:
        try:
            await client.aio.models.generate_content(
                model=m,
                contents="ping",
                config={"max_output_tokens": 1}
            )
            return m
        except Exception:
            continue
    return proposed_model

async def evaluate_company_ai(client: genai.Client, company: Dict[str, Any], model_name: str) -> CompanyEvaluation:
    context = (
        f"Company Name: {company['name']}\n"
        f"Website: {company['website']}\n"
        f"Registered City: {company['registered_city']}\n"
        f"Segment: {company['segment']}\n"
        f"Description: {company['description']}\n"
        f"Raw Scraped Text: {company['raw_scraped_text']}\n"
        f"Hiring Text: {company['hiring_text']}\n"
        f"Leadership Meta: {company['leadership_meta']}\n"
    )
    prompt = (
        f"Evaluate the company information according to the 6 ICP criteria:\n"
        f"C3 (Differentiated - 20 pts): IP-based patents, specialized advanced global machinery, or market-shaping processing innovations.\n"
        f"C4 (Decision-Maker Quality - 15 pts): Science-founders (PhDs, IIT/NIT) or Operator-founders demonstrating structural operational frameworks.\n"
        f"C5 (Growing Sector - 15 pts): Alignment with macro tailwinds such as PLI schemes, China+1 beneficiary paths, or Make in India.\n"
        f"C6 (Growth Signals - 15 pts): Verifying if the text exhibits 2+ concurrent signals out of: active hiring, facility expansion, recent certifications, current website updates, or visible financial growth.\n"
        f"C7 (Systems Maturity - 20 pts): Absolute verified signs of active ERP/SAP setups, automated dashboard reporting, or formal IT operations infrastructure.\n"
        f"C8 (Leadership Succession - 15 pts): Tangible evidence of Gen-2 transitions, independent directors, or distinct professional C-suite management layers.\n\n"
        f"Provide a highly personalized, contextual Line-1 email prospecting hook targeting the company's specific industrial moat or technological setup.\n\n"
        f"Context:\n{context}"
    )
    response = await client.aio.models.generate_content(
        model=model_name,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": CompanyEvaluation,
        }
    )
    return response.parsed

def calculate_score_and_band(evaluation: CompanyEvaluation) -> Tuple[float, str, str]:
    mapping = {"Weak": 0.0, "Moderate": 0.5, "Strong": 1.0}
    c3_score = mapping.get(evaluation.c3.rating, 0.0) * 20
    c4_score = mapping.get(evaluation.c4.rating, 0.0) * 15
    c5_score = mapping.get(evaluation.c5.rating, 0.0) * 15
    c6_score = mapping.get(evaluation.c6.rating, 0.0) * 15
    c7_score = mapping.get(evaluation.c7.rating, 0.0) * 20
    c8_score = mapping.get(evaluation.c8.rating, 0.0) * 15
    total = c3_score + c4_score + c5_score + c6_score + c7_score + c8_score
    if total >= 80:
        band = "Band A"
    elif total >= 60:
        band = "Band B"
    elif total >= 40:
        band = "Band C"
    else:
        band = "Band D"
    evidence_parts = [
        f"C3: {evaluation.c3.rating} ({evaluation.c3.excerpt})",
        f"C4: {evaluation.c4.rating} ({evaluation.c4.excerpt})",
        f"C5: {evaluation.c5.rating} ({evaluation.c5.excerpt})",
        f"C6: {evaluation.c6.rating} ({evaluation.c6.excerpt})",
        f"C7: {evaluation.c7.rating} ({evaluation.c7.excerpt})",
        f"C8: {evaluation.c8.rating} ({evaluation.c8.excerpt})"
    ]
    evidence = "; ".join(evidence_parts)
    return total, band, evidence

def static_filter(company: Dict[str, Any], target_cities: List[str], target_segments: List[str]) -> Tuple[bool, str]:
    if company["registered_city"].strip().lower() not in [c.strip().lower() for c in target_cities]:
        return False, f"Location mismatch: {company['registered_city']} is not in target locations {target_cities}"
    if company["segment"].strip().lower() not in [s.strip().lower() for s in target_segments]:
        return False, f"Segment mismatch: {company['segment']} is not in target segments {target_segments}"
    blacklist = ["distributor", "trader", "wholesaler", "dealer", "importer"]
    content_fields = [company["name"], company["description"], company["raw_scraped_text"]]
    combined_content = " ".join(content_fields).lower()
    for word in blacklist:
        if word in combined_content:
            return False, f"Blacklisted keyword matching trader/distributor: '{word}' found in company profile"
    revenue = company.get("revenue_cr")
    if revenue is not None:
        if revenue > 500:
            return False, f"Financial guardrail: Revenue of {revenue} Cr exceeds maximum limit of 500 Cr"
        if revenue < 10:
            return False, f"Financial guardrail: Revenue of {revenue} Cr is below minimum limit of 10 Cr"
    return True, ""

async def process_prospects(
    api_key: str,
    target_cities: List[str],
    target_segments: List[str],
    companies: List[Dict[str, Any]],
    proposed_model: str
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    client = genai.Client(api_key=api_key)
    try:
        model_name = await determine_working_model(client, proposed_model)
    except Exception:
        model_name = proposed_model
    print(f"Using Gemini model: {model_name}")
    passed_prospects = []
    disqualified_log = []
    
    cache_file = "evaluation_cache.json"
    cache = {}
    if os.path.exists(cache_file):
        with open(cache_file, "r", encoding="utf-8") as f:
            cache = json.load(f)
            
    for company in companies:
        is_valid, reason = static_filter(company, target_cities, target_segments)
        if not is_valid:
            disqualified_log.append({
                "name": company["name"],
                "reason": reason
            })
            cache[company["name"]] = {"status": "disqualified", "reason": reason}
            continue
            
        if company["name"] in cache:
            cached_data = cache[company["name"]]
            if cached_data.get("status") == "passed":
                passed_prospects.append(cached_data["data"])
                print(f"Loaded from cache (Passed): {company['name']}")
            else:
                disqualified_log.append({
                    "name": company["name"],
                    "reason": cached_data["reason"]
                })
                print(f"Loaded from cache (Disqualified): {company['name']}")
            continue
            
        retries = 3
        delay = 5
        success = False
        for attempt in range(retries):
            try:
                eval_res = await evaluate_company_ai(client, company, model_name)
                score, band, evidence = calculate_score_and_band(eval_res)
                result_item = {
                    "Company Name": company["name"],
                    "Website": company["website"],
                    "Location": company["registered_city"],
                    "Segment": company["segment"],
                    "Scoring Evidence": evidence,
                    "Aggregated Score": score,
                    "Band": band,
                    "Outreach Hook": eval_res.email_hook
                }
                if band in ["Band A", "Band B"]:
                    passed_prospects.append(result_item)
                    cache[company["name"]] = {"status": "passed", "data": result_item}
                    print(f"Passed: {company['name']} -> Score: {score} ({band})")
                else:
                    reason_str = f"Disqualified in AI evaluation - Score: {score} ({band})"
                    disqualified_log.append({"name": company["name"], "reason": reason_str})
                    cache[company["name"]] = {"status": "disqualified", "reason": reason_str}
                    print(f"Disqualified: {company['name']} -> Score: {score} ({band})")
                
                with open(cache_file, "w", encoding="utf-8") as f:
                    json.dump(cache, f, indent=2)
                    
                success = True
                await asyncio.sleep(2)
                break
            except Exception as e:
                reason_str = f"AI Evaluation failed with error: {str(e)}"
                if "429" in str(e) or "503" in str(e) or "404" in str(e):
                    if attempt < retries - 1:
                        await asyncio.sleep(delay)
                        delay *= 2
                        continue
                disqualified_log.append({
                    "name": company["name"],
                    "reason": reason_str
                })
                print(f"Failed processing {company['name']}: {str(e)}")
                break
                
        if not success:
            cache[company["name"]] = {"status": "disqualified", "reason": "Execution failed after exhaustion of runtime retries"}
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(cache, f, indent=2)
            
    return passed_prospects, disqualified_log

def export_results(passed: List[Dict[str, Any]], disqualified: List[Dict[str, Any]], csv_path: str, log_path: str):
    fieldnames = [
        "Company Name", "Website", "Location", "Segment",
        "Scoring Evidence", "Aggregated Score", "Band", "Outreach Hook"
    ]
    with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in passed:
            writer.writerow(row)
    with open(log_path, mode="w", encoding="utf-8") as f:
        for idx, entry in enumerate(disqualified, 1):
            f.write(f"{idx}. Company: {entry['name']} | Disqualification Reason: {entry['reason']}\n")

def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    proposed_model = "gemini-1.5-pro"
    for arg in sys.argv:
        if arg.startswith("--api-key="):
            api_key = arg.split("=")[1]
        elif arg.startswith("--model="):
            proposed_model = arg.split("=")[1]
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable or --api-key=<key> argument is required.")
        sys.exit(1)
        
    if not os.path.exists("companies.json"):
        print("Error: companies.json database file not found.")
        sys.exit(1)
        
    with open("companies.json", "r", encoding="utf-8") as f:
        companies_data = json.load(f)
        
    target_cities = ["Hyderabad"]
    target_segments = ["Specialty Biotech", "Precision Auto Components"]
    
    print("Ingesting target prospects from companies.json...")
    passed, disqualified = asyncio.run(process_prospects(api_key, target_cities, target_segments, companies_data, proposed_model))
    
    csv_out = "prospects_pass.csv"
    log_out = "disqualified_log.txt"
    export_results(passed, disqualified, csv_out, log_out)
    print(f"Processing complete. Files written out.")

if __name__ == "__main__":
    main()